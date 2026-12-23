package httpapi

import (
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"regexp"
	"time"

	"github.com/alikhanaslanuly/water_smart/backend/internal/domain"
	"github.com/alikhanaslanuly/water_smart/backend/internal/service"
)

const (
	maxBodyBytes   = 16 << 10
	maxSeq         = 1<<53 - 1
	maxClockAhead  = 10 * time.Second
	maxMeasuredAge = 24 * time.Hour
)

// validationError is a message that is safe to return to the client with status 400.
type validationError string

func (e validationError) Error() string { return string(e) }

var identifier = regexp.MustCompile(`^[A-Za-z0-9_-]{1,64}$`)

func checkIdentifier(name, value string) error {
	if value == "" {
		return validationError(name + " is required")
	}
	if !identifier.MatchString(value) {
		return validationError(name + " must be 1 to 64 letters, digits, hyphens or underscores")
	}
	return nil
}

func decodeBody(w http.ResponseWriter, r *http.Request, dst any) error {
	dec := json.NewDecoder(http.MaxBytesReader(w, r.Body, maxBodyBytes))
	err := dec.Decode(dst)
	var typeErr *json.UnmarshalTypeError
	var sizeErr *http.MaxBytesError
	switch {
	case err == nil:
	case errors.As(err, &sizeErr):
		return validationError("body is larger than 16 KiB")
	case errors.As(err, &typeErr) && typeErr.Field != "":
		return validationError(fmt.Sprintf("%s has a wrong type", typeErr.Field))
	case errors.As(err, &typeErr):
		return validationError("body must be a JSON object")
	default:
		return validationError("body is not valid JSON")
	}
	if _, err := dec.Token(); !errors.Is(err, io.EOF) {
		return validationError("body must contain one JSON object")
	}
	return nil
}

type measurementRequest struct {
	DeviceID     *string  `json:"device_id"`
	SessionID    *string  `json:"session_id"`
	Seq          *int64   `json:"seq"`
	WaterLevelCM *float64 `json:"water_level_cm"`
	RawLevelCM   *float64 `json:"raw_level_cm"`
	SensorOK     *bool    `json:"sensor_ok"`
	MeasuredAt   *string  `json:"measured_at"`
}

func parseMeasurement(w http.ResponseWriter, r *http.Request, now time.Time) (service.SubmitInput, error) {
	var in service.SubmitInput
	var req measurementRequest
	if err := decodeBody(w, r, &req); err != nil {
		return in, err
	}
	if err := checkIdentifier("device_id", deref(req.DeviceID)); err != nil {
		return in, err
	}
	if err := checkIdentifier("session_id", deref(req.SessionID)); err != nil {
		return in, err
	}
	if req.Seq == nil {
		return in, validationError("seq is required")
	}
	if *req.Seq < 0 || *req.Seq > maxSeq {
		return in, validationError("seq must be from 0 to 9007199254740991")
	}
	if req.SensorOK == nil {
		return in, validationError("sensor_ok is required")
	}
	if *req.SensorOK && req.WaterLevelCM == nil {
		return in, validationError("water_level_cm is required when sensor_ok is true")
	}
	if req.MeasuredAt == nil {
		return in, validationError("measured_at is required")
	}
	measured, err := parseUTC("measured_at", *req.MeasuredAt)
	if err != nil {
		return in, err
	}
	if measured.After(now.Add(maxClockAhead)) {
		return in, validationError("measured_at is more than 10 s ahead of the server, synchronise the device clock")
	}
	if measured.Before(now.Add(-maxMeasuredAge)) {
		return in, validationError("measured_at is more than 24 h old, synchronise the device clock")
	}
	return service.SubmitInput{
		DeviceID: *req.DeviceID, SessionID: *req.SessionID, Seq: *req.Seq,
		WaterLevelCM: req.WaterLevelCM, RawLevelCM: req.RawLevelCM,
		SensorOK: *req.SensorOK, MeasuredAt: measured,
	}, nil
}

type thresholdsRequest struct {
	DeviceID   *string  `json:"device_id"`
	WarningCM  *float64 `json:"warning_cm"`
	CriticalCM *float64 `json:"critical_cm"`
}

func parseThresholds(w http.ResponseWriter, r *http.Request) (thresholdsRequest, error) {
	var req thresholdsRequest
	if err := decodeBody(w, r, &req); err != nil {
		return req, err
	}
	if err := checkIdentifier("device_id", deref(req.DeviceID)); err != nil {
		return req, err
	}
	switch {
	case req.WarningCM == nil:
		return req, validationError("warning_cm is required")
	case req.CriticalCM == nil:
		return req, validationError("critical_cm is required")
	case *req.WarningCM <= 0:
		return req, validationError("warning_cm must be greater than 0")
	case *req.CriticalCM <= *req.WarningCM:
		return req, validationError("critical_cm must be greater than warning_cm")
	case *req.CriticalCM > domain.MaxLevelCM:
		return req, validationError("critical_cm must not exceed 400")
	}
	return req, nil
}

func parseDeviceID(r *http.Request) (string, error) {
	id := r.URL.Query().Get("device_id")
	return id, checkIdentifier("device_id", id)
}

func parseHistoryQuery(r *http.Request) (service.HistoryQuery, error) {
	var q service.HistoryQuery
	var err error
	if q.DeviceID, err = parseDeviceID(r); err != nil {
		return q, err
	}
	if q.From, err = parseTimeParam(r, "from"); err != nil {
		return q, err
	}
	if q.To, err = parseTimeParam(r, "to"); err != nil {
		return q, err
	}
	if q.From != nil && q.To != nil && q.To.Before(*q.From) {
		return q, validationError("to must not be earlier than from")
	}
	q.Limit, err = parseLimit(r, 1000, 5000)
	return q, err
}

func parseTimeParam(r *http.Request, name string) (*time.Time, error) {
	raw := r.URL.Query().Get(name)
	if raw == "" {
		return nil, nil
	}
	t, err := parseUTC(name, raw)
	if err != nil {
		return nil, err
	}
	return &t, nil
}

func parseUTC(name, raw string) (time.Time, error) {
	t, err := time.Parse(time.RFC3339, raw)
	if err != nil {
		return t, validationError(name + " must be an RFC 3339 UTC time, for example 2026-12-24T10:00:00Z")
	}
	if _, offset := t.Zone(); offset != 0 {
		return t, validationError(name + " must be in UTC")
	}
	return t.UTC(), nil
}

func deref(s *string) string {
	if s == nil {
		return ""
	}
	return *s
}
