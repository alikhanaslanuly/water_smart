package httpapi

import (
	"time"

	"github.com/alikhanaslanuly/water_smart/backend/internal/domain"
	"github.com/alikhanaslanuly/water_smart/backend/internal/service"
)

type measurementDTO struct {
	ID         int64     `json:"id"`
	SessionID  string    `json:"session_id"`
	Seq        int64     `json:"seq"`
	LevelCM    *float64  `json:"level_cm"`
	RawLevelCM *float64  `json:"raw_level_cm"`
	Valid      bool      `json:"valid"`
	MeasuredAt time.Time `json:"measured_at"`
	ReceivedAt time.Time `json:"received_at"`
	RecordedAt time.Time `json:"recorded_at"`
}

func newMeasurementDTO(m domain.Measurement) measurementDTO {
	dto := measurementDTO{
		ID: m.ID, SessionID: m.SessionID, Seq: m.Seq, LevelCM: m.LevelCM, RawLevelCM: m.RawLevelCM, Valid: m.Valid,
		MeasuredAt: m.MeasuredAt.UTC(), ReceivedAt: m.ReceivedAt.UTC(), RecordedAt: m.RecordedAt.UTC(),
	}
	if !m.Valid {
		dto.LevelCM = nil // an invalid level must never be plotted as a reading
	}
	return dto
}

type eventDTO struct {
	ID         int64         `json:"id"`
	DeviceID   string        `json:"device_id"`
	Type       string        `json:"type"`
	FromState  *domain.State `json:"from_state"`
	ToState    *domain.State `json:"to_state"`
	LevelCM    *float64      `json:"level_cm"`
	OccurredAt time.Time     `json:"occurred_at"`
}

func newEventDTO(e domain.Event) eventDTO {
	return eventDTO{
		ID: e.ID, DeviceID: e.DeviceID, Type: e.Type, FromState: optional(e.FromState), ToState: optional(e.ToState),
		LevelCM: e.LevelCM, OccurredAt: e.OccurredAt.UTC(),
	}
}

type thresholdsDTO struct {
	DeviceID   string    `json:"device_id"`
	WarningCM  float64   `json:"warning_cm"`
	CriticalCM float64   `json:"critical_cm"`
	UpdatedAt  time.Time `json:"updated_at"`
}

func newThresholdsDTO(id string, t domain.Thresholds) thresholdsDTO {
	return thresholdsDTO{DeviceID: id, WarningCM: t.WarningCM, CriticalCM: t.CriticalCM, UpdatedAt: t.UpdatedAt.UTC()}
}

type deviceDTO struct {
	ID         string     `json:"id"`
	Name       string     `json:"name"`
	Online     bool       `json:"online"`
	LastSeenAt *time.Time `json:"last_seen_at"`
	CreatedAt  time.Time  `json:"created_at"`
}

type statusDTO struct {
	DeviceID           string           `json:"device_id"`
	State              domain.State     `json:"state"`
	LastKnownState     *domain.State    `json:"last_known_state"`
	LevelCM            *float64         `json:"level_cm"`
	LastValidAt        *time.Time       `json:"last_valid_at"`
	ValidReadingAgeSec *int             `json:"valid_reading_age_sec"`
	LatestSensorOK     bool             `json:"latest_sensor_ok"`
	Online             bool             `json:"online"`
	LastSeenAt         *time.Time       `json:"last_seen_at"`
	Thresholds         statusThresholds `json:"thresholds"`
	Trend              trendDTO         `json:"trend"`
	Pump               pumpDTO          `json:"pump"`
}

type statusThresholds struct {
	WarningCM  float64 `json:"warning_cm"`
	CriticalCM float64 `json:"critical_cm"`
}

type trendDTO struct {
	RateCMPerMin      *float64 `json:"rate_cm_per_min"`
	ETAToCriticalSec  *int     `json:"eta_to_critical_sec"`
	UnavailableReason *string  `json:"unavailable_reason"`
}

type pumpDTO struct {
	Mode   string `json:"mode"`
	State  string `json:"state"`
	Reason string `json:"reason"`
}

func newStatusDTO(s service.Status) statusDTO {
	return statusDTO{
		DeviceID: s.Device.ID, State: s.State, LastKnownState: optional(s.Device.LastKnownState),
		LevelCM: s.Device.LastValidLevelCM, LastValidAt: utc(s.Device.LastValidAt), ValidReadingAgeSec: s.AgeSec,
		LatestSensorOK: s.Device.LatestSensorOK, Online: s.Online, LastSeenAt: utc(s.Device.LastSeenAt),
		Thresholds: statusThresholds{WarningCM: s.Thresholds.WarningCM, CriticalCM: s.Thresholds.CriticalCM},
		Trend: trendDTO{
			RateCMPerMin: s.Trend.RateCMPerMin, ETAToCriticalSec: s.Trend.ETASec, UnavailableReason: optional(s.Trend.UnavailableReason),
		},
		Pump: pumpDTO{Mode: "simulated", State: s.Pump.State, Reason: s.Pump.Reason},
	}
}

// optional turns an empty string into JSON null.
func optional[T ~string](v T) *T {
	if v == "" {
		return nil
	}
	return &v
}

func utc(t *time.Time) *time.Time {
	if t == nil {
		return nil
	}
	u := t.UTC()
	return &u
}
