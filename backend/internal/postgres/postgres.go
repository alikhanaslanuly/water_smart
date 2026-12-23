// Package postgres implements the repository with PostgreSQL.
package postgres

import (
	"context"
	"errors"
	"fmt"
	"slices"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"

	"github.com/alikhanaslanuly/water_smart/backend/internal/domain"
	"github.com/alikhanaslanuly/water_smart/backend/internal/service"
)

type Repository struct {
	pool *pgxpool.Pool
}

var _ service.Repository = (*Repository)(nil)

func New(pool *pgxpool.Pool) *Repository { return &Repository{pool: pool} }

func (r *Repository) Ping(ctx context.Context) error { return r.pool.Ping(ctx) }

const deviceSelect = `
SELECT d.id, d.name, d.created_at, d.online, d.last_seen_at, d.last_recorded_at, d.latest_sensor_ok,
       d.last_valid_at, d.last_valid_level_cm, COALESCE(d.last_known_state, ''), d.pump_on,
       t.warning_cm, t.critical_cm, t.updated_at
FROM devices d JOIN thresholds t ON t.device_id = d.id`

func scanDevice(row pgx.Row) (domain.Device, domain.Thresholds, error) {
	var d domain.Device
	var t domain.Thresholds
	err := row.Scan(&d.ID, &d.Name, &d.CreatedAt, &d.Online, &d.LastSeenAt, &d.LastRecordedAt, &d.LatestSensorOK,
		&d.LastValidAt, &d.LastValidLevelCM, &d.LastKnownState, &d.PumpOn,
		&t.WarningCM, &t.CriticalCM, &t.UpdatedAt)
	if errors.Is(err, pgx.ErrNoRows) {
		return d, t, domain.ErrDeviceNotFound
	}
	return d, t, err
}

// EnsureDevice registers an unknown device with default thresholds.
func (r *Repository) EnsureDevice(ctx context.Context, id string) error {
	var exists bool
	if err := r.pool.QueryRow(ctx, `SELECT EXISTS (SELECT 1 FROM thresholds WHERE device_id = $1)`, id).Scan(&exists); err != nil {
		return fmt.Errorf("find device: %w", err)
	}
	if exists {
		return nil
	}
	return pgx.BeginFunc(ctx, r.pool, func(tx pgx.Tx) error {
		if _, err := tx.Exec(ctx, `INSERT INTO devices (id, name) VALUES ($1, $1) ON CONFLICT DO NOTHING`, id); err != nil {
			return fmt.Errorf("register device: %w", err)
		}
		if _, err := tx.Exec(ctx, `INSERT INTO thresholds (device_id, warning_cm, critical_cm) VALUES ($1, $2, $3) ON CONFLICT DO NOTHING`,
			id, domain.DefaultWarningCM, domain.DefaultCriticalCM); err != nil {
			return fmt.Errorf("set default thresholds: %w", err)
		}
		return nil
	})
}

type deviceTx struct {
	tx         pgx.Tx
	device     domain.Device
	thresholds domain.Thresholds
}

// InDeviceTx locks the device row, so concurrent packets of one device run one by one.
func (r *Repository) InDeviceTx(ctx context.Context, id string, fn func(service.DeviceTx) error) error {
	return pgx.BeginFunc(ctx, r.pool, func(tx pgx.Tx) error {
		d, t, err := scanDevice(tx.QueryRow(ctx, deviceSelect+` WHERE d.id = $1 FOR UPDATE OF d`, id))
		if err != nil {
			return fmt.Errorf("lock device: %w", err)
		}
		return fn(&deviceTx{tx: tx, device: d, thresholds: t})
	})
}

func (t *deviceTx) Device() domain.Device         { return t.device }
func (t *deviceTx) Thresholds() domain.Thresholds { return t.thresholds }

const measurementColumns = `id, device_id, session_id, seq, level_cm, raw_level_cm, valid, measured_at, received_at, recorded_at`

func scanMeasurement(row pgx.Row) (domain.Measurement, error) {
	var m domain.Measurement
	err := row.Scan(&m.ID, &m.DeviceID, &m.SessionID, &m.Seq, &m.LevelCM, &m.RawLevelCM, &m.Valid,
		&m.MeasuredAt, &m.ReceivedAt, &m.RecordedAt)
	return m, err
}

func (t *deviceTx) InsertMeasurement(ctx context.Context, m domain.Measurement) (domain.Measurement, bool, error) {
	stored, err := scanMeasurement(t.tx.QueryRow(ctx, `
INSERT INTO measurements (device_id, session_id, seq, level_cm, raw_level_cm, valid, measured_at, received_at, recorded_at)
VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
ON CONFLICT (device_id, session_id, seq) DO NOTHING
RETURNING `+measurementColumns,
		m.DeviceID, m.SessionID, m.Seq, m.LevelCM, m.RawLevelCM, m.Valid, m.MeasuredAt, m.ReceivedAt, m.RecordedAt))
	if err == nil {
		return stored, true, nil
	}
	if !errors.Is(err, pgx.ErrNoRows) {
		return stored, false, fmt.Errorf("insert measurement: %w", err)
	}
	stored, err = scanMeasurement(t.tx.QueryRow(ctx,
		`SELECT `+measurementColumns+` FROM measurements WHERE device_id = $1 AND session_id = $2 AND seq = $3`,
		m.DeviceID, m.SessionID, m.Seq))
	if err != nil {
		return stored, false, fmt.Errorf("read duplicate: %w", err)
	}
	return stored, false, nil
}

func nullState(s domain.State) *string {
	if s == "" {
		return nil
	}
	v := string(s)
	return &v
}

func (t *deviceTx) InsertEvent(ctx context.Context, e domain.Event) error {
	_, err := t.tx.Exec(ctx, `
INSERT INTO events (device_id, type, from_state, to_state, level_cm, measurement_id, occurred_at)
VALUES ($1, $2, $3, $4, $5, $6, $7)`,
		e.DeviceID, e.Type, nullState(e.FromState), nullState(e.ToState), e.LevelCM, e.MeasurementID, e.OccurredAt)
	if err != nil {
		return fmt.Errorf("insert event: %w", err)
	}
	return nil
}

func (t *deviceTx) SaveDevice(ctx context.Context, d domain.Device) error {
	_, err := t.tx.Exec(ctx, `
UPDATE devices SET online = $2, last_seen_at = $3, last_recorded_at = $4, latest_sensor_ok = $5,
       last_valid_at = $6, last_valid_level_cm = $7, last_known_state = $8, pump_on = $9
WHERE id = $1`,
		d.ID, d.Online, d.LastSeenAt, d.LastRecordedAt, d.LatestSensorOK,
		d.LastValidAt, d.LastValidLevelCM, nullState(d.LastKnownState), d.PumpOn)
	if err != nil {
		return fmt.Errorf("save device: %w", err)
	}
	return nil
}

func (r *Repository) Device(ctx context.Context, id string) (domain.Device, domain.Thresholds, error) {
	return scanDevice(r.pool.QueryRow(ctx, deviceSelect+` WHERE d.id = $1`, id))
}

func (r *Repository) Devices(ctx context.Context) ([]domain.Device, error) {
	rows, err := r.pool.Query(ctx, deviceSelect+` ORDER BY d.id`)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, func(row pgx.CollectableRow) (domain.Device, error) {
		d, _, err := scanDevice(row)
		return d, err
	})
}

func (r *Repository) SilentDevices(ctx context.Context, seenBefore time.Time) ([]string, error) {
	rows, err := r.pool.Query(ctx, `SELECT id FROM devices WHERE online AND last_seen_at < $1`, seenBefore)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, pgx.RowTo[string])
}

func (r *Repository) ValidPoints(ctx context.Context, id string, since time.Time) ([]domain.Point, error) {
	rows, err := r.pool.Query(ctx, `
SELECT recorded_at, level_cm FROM measurements
WHERE device_id = $1 AND recorded_at >= $2 AND valid ORDER BY recorded_at, id`, id, since)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, pgx.RowToStructByPos[domain.Point])
}

// Measurements returns the newest records of the period in ascending order.
func (r *Repository) Measurements(ctx context.Context, q service.HistoryQuery) ([]domain.Measurement, error) {
	rows, err := r.pool.Query(ctx, `
SELECT `+measurementColumns+` FROM measurements
WHERE device_id = $1
  AND ($2::timestamptz IS NULL OR recorded_at >= $2)
  AND ($3::timestamptz IS NULL OR recorded_at <= $3)
ORDER BY recorded_at DESC, id DESC LIMIT $4`, q.DeviceID, q.From, q.To, q.Limit)
	if err != nil {
		return nil, err
	}
	items, err := pgx.CollectRows(rows, func(row pgx.CollectableRow) (domain.Measurement, error) { return scanMeasurement(row) })
	if err != nil {
		return nil, err
	}
	slices.Reverse(items)
	return items, nil
}

func (r *Repository) Events(ctx context.Context, id string, limit int) ([]domain.Event, error) {
	rows, err := r.pool.Query(ctx, `
SELECT id, device_id, type, COALESCE(from_state, ''), COALESCE(to_state, ''), level_cm, measurement_id, occurred_at
FROM events WHERE device_id = $1 ORDER BY occurred_at DESC, id DESC LIMIT $2`, id, limit)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, pgx.RowToStructByPos[domain.Event])
}

func (r *Repository) UpdateThresholds(ctx context.Context, id string, warning, critical float64, at time.Time) (domain.Thresholds, error) {
	var t domain.Thresholds
	err := r.pool.QueryRow(ctx, `
UPDATE thresholds SET warning_cm = $2, critical_cm = $3, updated_at = $4 WHERE device_id = $1
RETURNING warning_cm, critical_cm, updated_at`, id, warning, critical, at).Scan(&t.WarningCM, &t.CriticalCM, &t.UpdatedAt)
	if errors.Is(err, pgx.ErrNoRows) {
		return t, domain.ErrDeviceNotFound
	}
	return t, err
}
