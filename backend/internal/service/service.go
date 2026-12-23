// Package service implements the use cases of the API on top of the domain rules.
package service

import (
	"context"
	"math"
	"time"

	"github.com/alikhanaslanuly/water_smart/backend/internal/domain"
)

// Clock makes time replaceable, so tests do not wait for the 15 s timeout.
type Clock interface {
	Now() time.Time
}

type SystemClock struct{}

func (SystemClock) Now() time.Time { return time.Now().UTC() }

// DeviceTx is a transaction that holds the lock of one device.
type DeviceTx interface {
	Device() domain.Device
	Thresholds() domain.Thresholds
	// InsertMeasurement stores m. If the packet already exists, it returns the stored
	// record and false.
	InsertMeasurement(ctx context.Context, m domain.Measurement) (domain.Measurement, bool, error)
	InsertEvent(ctx context.Context, e domain.Event) error
	SaveDevice(ctx context.Context, d domain.Device) error
}

type Repository interface {
	Ping(ctx context.Context) error
	EnsureDevice(ctx context.Context, id string) error
	InDeviceTx(ctx context.Context, id string, fn func(DeviceTx) error) error
	Device(ctx context.Context, id string) (domain.Device, domain.Thresholds, error)
	Devices(ctx context.Context) ([]domain.Device, error)
	SilentDevices(ctx context.Context, seenBefore time.Time) ([]string, error)
	ValidPoints(ctx context.Context, id string, since time.Time) ([]domain.Point, error)
	Measurements(ctx context.Context, q HistoryQuery) ([]domain.Measurement, error)
	Events(ctx context.Context, id string, limit int) ([]domain.Event, error)
	UpdateThresholds(ctx context.Context, id string, warning, critical float64, at time.Time) (domain.Thresholds, error)
}

type HistoryQuery struct {
	DeviceID string
	From, To *time.Time
	Limit    int
}

type Service struct {
	repo           Repository
	clock          Clock
	estimator      domain.Estimator
	offlineTimeout time.Duration
}

func New(repo Repository, clock Clock, estimator domain.Estimator, offlineTimeout time.Duration) *Service {
	return &Service{repo: repo, clock: clock, estimator: estimator, offlineTimeout: offlineTimeout}
}

func (s *Service) Now() time.Time { return s.clock.Now().UTC() }

func (s *Service) Ping(ctx context.Context) error { return s.repo.Ping(ctx) }

type SubmitInput struct {
	DeviceID     string
	SessionID    string
	Seq          int64
	WaterLevelCM *float64
	RawLevelCM   *float64
	SensorOK     bool
	MeasuredAt   time.Time
}

type SubmitResult struct {
	ID         int64
	Duplicate  bool
	Valid      bool
	State      domain.State
	ReceivedAt time.Time
}

// Submit stores a packet, the new device state and its events in one transaction.
func (s *Service) Submit(ctx context.Context, in SubmitInput) (SubmitResult, error) {
	if err := s.repo.EnsureDevice(ctx, in.DeviceID); err != nil {
		return SubmitResult{}, err
	}
	var result SubmitResult
	err := s.repo.InDeviceTx(ctx, in.DeviceID, func(tx DeviceTx) error {
		// The time is taken after the lock, so packets of one device are strictly ordered.
		now := s.Now()
		d := tx.Device()

		recorded := in.MeasuredAt.UTC()
		if recorded.After(now) {
			recorded = now
		}
		stored, inserted, err := tx.InsertMeasurement(ctx, domain.Measurement{
			DeviceID: in.DeviceID, SessionID: in.SessionID, Seq: in.Seq,
			LevelCM: in.WaterLevelCM, RawLevelCM: in.RawLevelCM,
			Valid:      in.SensorOK && plausible(in.WaterLevelCM),
			MeasuredAt: in.MeasuredAt.UTC(), ReceivedAt: now, RecordedAt: recorded,
		})
		if err != nil {
			return err
		}
		if err := s.registerContact(ctx, tx, &d, now); err != nil {
			return err
		}
		if inserted {
			if err := applyReading(ctx, tx, &d, stored); err != nil {
				return err
			}
		}
		if err := tx.SaveDevice(ctx, d); err != nil {
			return err
		}
		result = SubmitResult{
			ID: stored.ID, Duplicate: !inserted, Valid: stored.Valid,
			State: s.currentState(d, now), ReceivedAt: stored.ReceivedAt,
		}
		return nil
	})
	return result, err
}

func plausible(level *float64) bool {
	return level != nil && *level >= domain.MinLevelCM && *level <= domain.MaxLevelCM
}

// registerContact updates connectivity. If the timeout expired but the background check
// has not run yet, the missed OFFLINE event is written before ONLINE.
func (s *Service) registerContact(ctx context.Context, tx DeviceTx, d *domain.Device, now time.Time) error {
	if d.Online && s.silent(*d, now) {
		if err := s.markOffline(ctx, tx, d); err != nil {
			return err
		}
	}
	if !d.Online {
		if err := tx.InsertEvent(ctx, domain.Event{DeviceID: d.ID, Type: domain.EventOnline, OccurredAt: now}); err != nil {
			return err
		}
		d.Online = true
	}
	d.LastSeenAt = &now
	return nil
}

func (s *Service) markOffline(ctx context.Context, tx DeviceTx, d *domain.Device) error {
	d.Online = false
	return tx.InsertEvent(ctx, domain.Event{
		DeviceID: d.ID, Type: domain.EventOffline, OccurredAt: d.LastSeenAt.Add(s.offlineTimeout),
	})
}

// applyReading changes the water state. Late packets are only stored (D-05).
func applyReading(ctx context.Context, tx DeviceTx, d *domain.Device, m domain.Measurement) error {
	if d.LastRecordedAt != nil && m.RecordedAt.Before(*d.LastRecordedAt) {
		return nil
	}
	d.LastRecordedAt = &m.RecordedAt
	d.LatestSensorOK = m.Valid
	if !m.Valid {
		return nil
	}
	previous := d.LastKnownState
	next := domain.NextState(previous, *m.LevelCM, tx.Thresholds())
	if eventType, changed := domain.StateEvent(previous, next); changed {
		if err := tx.InsertEvent(ctx, domain.Event{
			DeviceID: d.ID, Type: eventType, FromState: previous, ToState: next,
			LevelCM: m.LevelCM, MeasurementID: &m.ID, OccurredAt: m.RecordedAt,
		}); err != nil {
			return err
		}
	}
	d.LastKnownState = next
	d.PumpOn = domain.NextPump(d.PumpOn, next)
	d.LastValidAt = &m.RecordedAt
	d.LastValidLevelCM = m.LevelCM
	return nil
}

func (s *Service) silent(d domain.Device, now time.Time) bool {
	return d.LastSeenAt == nil || now.Sub(*d.LastSeenAt) > s.offlineTimeout
}

func (s *Service) currentState(d domain.Device, now time.Time) domain.State {
	if d.LastValidAt == nil || now.Sub(*d.LastValidAt) > s.offlineTimeout {
		return domain.StateNoData
	}
	return d.LastKnownState
}

// CheckOffline writes one OFFLINE event for every device whose timeout has expired.
func (s *Service) CheckOffline(ctx context.Context) error {
	ids, err := s.repo.SilentDevices(ctx, s.Now().Add(-s.offlineTimeout))
	if err != nil {
		return err
	}
	for _, id := range ids {
		err := s.repo.InDeviceTx(ctx, id, func(tx DeviceTx) error {
			// A packet may have arrived between the query and the lock.
			d := tx.Device()
			if !d.Online || !s.silent(d, s.Now()) {
				return nil
			}
			if err := s.markOffline(ctx, tx, &d); err != nil {
				return err
			}
			return tx.SaveDevice(ctx, d)
		})
		if err != nil {
			return err
		}
	}
	return nil
}

type PumpStatus struct {
	State  string
	Reason string
}

type Status struct {
	Device     domain.Device
	Thresholds domain.Thresholds
	State      domain.State
	AgeSec     *int
	Online     bool
	Trend      domain.Trend
	Pump       PumpStatus
}

func (s *Service) Status(ctx context.Context, deviceID string) (Status, error) {
	d, t, err := s.repo.Device(ctx, deviceID)
	if err != nil {
		return Status{}, err
	}
	now := s.Now()
	st := Status{Device: d, Thresholds: t, State: s.currentState(d, now), Online: !s.silent(d, now)}
	if d.LastValidAt != nil {
		age := int(math.Max(0, now.Sub(*d.LastValidAt).Seconds()))
		st.AgeSec = &age
	}
	switch {
	case !st.Online:
		st.Trend = domain.Trend{UnavailableReason: domain.ReasonOffline}
	case st.State == domain.StateNoData:
		st.Trend = domain.Trend{UnavailableReason: domain.ReasonNoData}
	default:
		points, err := s.repo.ValidPoints(ctx, deviceID, d.LastValidAt.Add(-s.estimator.Window()))
		if err != nil {
			return Status{}, err
		}
		st.Trend = s.estimator.Estimate(points, t.CriticalCM, now)
	}
	st.Pump = pumpStatus(d, st)
	return st, nil
}

// pumpStatus applies the interlock: without current data the pump is INHIBITED (D-15).
func pumpStatus(d domain.Device, st Status) PumpStatus {
	switch {
	case !st.Online:
		return PumpStatus{"INHIBITED", domain.ReasonOffline}
	case st.State == domain.StateNoData:
		return PumpStatus{"INHIBITED", domain.ReasonNoData}
	}
	state := "OFF"
	if d.PumpOn {
		state = "ON"
	}
	switch st.State {
	case domain.StateCritical:
		return PumpStatus{state, "Critical water level"}
	case domain.StateWarning:
		return PumpStatus{state, "Warning zone: previous pump state is kept"}
	default:
		return PumpStatus{state, "Water level is in the normal range"}
	}
}

func (s *Service) History(ctx context.Context, q HistoryQuery) ([]domain.Measurement, error) {
	if _, _, err := s.repo.Device(ctx, q.DeviceID); err != nil {
		return nil, err
	}
	return s.repo.Measurements(ctx, q)
}

func (s *Service) Events(ctx context.Context, deviceID string, limit int) ([]domain.Event, error) {
	if _, _, err := s.repo.Device(ctx, deviceID); err != nil {
		return nil, err
	}
	return s.repo.Events(ctx, deviceID, limit)
}

func (s *Service) Thresholds(ctx context.Context, deviceID string) (domain.Thresholds, error) {
	_, t, err := s.repo.Device(ctx, deviceID)
	return t, err
}

func (s *Service) UpdateThresholds(ctx context.Context, deviceID string, warning, critical float64) (domain.Thresholds, error) {
	return s.repo.UpdateThresholds(ctx, deviceID, warning, critical, s.Now())
}

type DeviceInfo struct {
	Device domain.Device
	Online bool
}

func (s *Service) Devices(ctx context.Context) ([]DeviceInfo, error) {
	list, err := s.repo.Devices(ctx)
	if err != nil {
		return nil, err
	}
	now := s.Now()
	out := make([]DeviceInfo, len(list))
	for i, d := range list {
		out[i] = DeviceInfo{Device: d, Online: !s.silent(d, now)}
	}
	return out, nil
}
