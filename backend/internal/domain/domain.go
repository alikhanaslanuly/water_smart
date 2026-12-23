// Package domain holds the rules of the system: water state, simulated pump and
// forecast. It does not know about HTTP or SQL.
package domain

import (
	"errors"
	"time"
)

var ErrDeviceNotFound = errors.New("device not found")

type State string

const (
	StateNormal   State = "NORMAL"
	StateWarning  State = "WARNING"
	StateCritical State = "CRITICAL"
	StateNoData   State = "NO_DATA"
)

const (
	HysteresisCM       = 1.0
	MinLevelCM         = 0.0
	MaxLevelCM         = 400.0
	DefaultWarningCM   = 15.0
	DefaultCriticalCM  = 20.0
	EventOnline        = "ONLINE"
	EventOffline       = "OFFLINE"
	stateEventTypeBase = "STATE_"
)

type Thresholds struct {
	WarningCM  float64
	CriticalCM float64
	UpdatedAt  time.Time
}

// Device is the stored state of one sensor node. An empty LastKnownState means that
// no valid reading has been received yet.
type Device struct {
	ID               string
	Name             string
	CreatedAt        time.Time
	Online           bool
	LastSeenAt       *time.Time
	LastRecordedAt   *time.Time
	LatestSensorOK   bool
	LastValidAt      *time.Time
	LastValidLevelCM *float64
	LastKnownState   State
	PumpOn           bool
}

type Measurement struct {
	ID         int64
	DeviceID   string
	SessionID  string
	Seq        int64
	LevelCM    *float64
	RawLevelCM *float64
	Valid      bool
	MeasuredAt time.Time
	ReceivedAt time.Time
	RecordedAt time.Time
}

type Event struct {
	ID            int64
	DeviceID      string
	Type          string
	FromState     State
	ToState       State
	LevelCM       *float64
	MeasurementID *int64
	OccurredAt    time.Time
}

// NextState applies thresholds with hysteresis: a state is entered at its threshold
// and left only when the level is more than 1 cm below it.
func NextState(previous State, level float64, t Thresholds) State {
	switch {
	case level >= t.CriticalCM:
		return StateCritical
	case previous == StateCritical && level >= t.CriticalCM-HysteresisCM:
		return StateCritical
	case level >= t.WarningCM:
		return StateWarning
	case (previous == StateWarning || previous == StateCritical) && level >= t.WarningCM-HysteresisCM:
		return StateWarning
	default:
		return StateNormal
	}
}

// NextPump returns whether the simulated pump should run after a valid reading.
func NextPump(running bool, s State) bool {
	switch s {
	case StateCritical:
		return true
	case StateNormal:
		return false
	default:
		return running
	}
}

// StateEvent returns the event for a state change, or false if there is none.
// The first reading of a device is an event only if it is not NORMAL.
func StateEvent(previous, next State) (string, bool) {
	if previous == next || (previous == "" && next == StateNormal) {
		return "", false
	}
	return stateEventTypeBase + string(next), true
}
