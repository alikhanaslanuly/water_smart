// Package httpapi maps the REST contract (api/openapi.yaml) to the service.
package httpapi

import (
	"context"
	"crypto/subtle"
	"encoding/json"
	"errors"
	"fmt"
	"log/slog"
	"net/http"
	"slices"
	"strconv"
	"time"

	"github.com/go-chi/chi/v5"
	"github.com/go-chi/chi/v5/middleware"

	"github.com/alikhanaslanuly/water_smart/backend/internal/domain"
	"github.com/alikhanaslanuly/water_smart/backend/internal/service"
)

type Options struct {
	DeviceKey   string
	AdminKey    string
	CORSOrigins []string
}

type handler struct {
	svc *service.Service
}

func New(svc *service.Service, opts Options) http.Handler {
	h := handler{svc: svc}
	r := chi.NewRouter()
	r.Use(middleware.Recoverer, cors(opts.CORSOrigins))
	r.NotFound(func(w http.ResponseWriter, _ *http.Request) {
		writeError(w, http.StatusNotFound, "not_found", "unknown route")
	})
	r.MethodNotAllowed(func(w http.ResponseWriter, _ *http.Request) {
		writeError(w, http.StatusMethodNotAllowed, "validation_error", "method not allowed")
	})

	r.Get("/health", h.health)
	r.Route("/api/v1", func(r chi.Router) {
		r.With(requireKey(opts.DeviceKey)).Post("/measurements", h.submit)
		r.Get("/measurements", h.history)
		r.Get("/status", h.status)
		r.Get("/events", h.events)
		r.Get("/thresholds", h.thresholds)
		r.With(requireKey(opts.AdminKey)).Put("/thresholds", h.updateThresholds)
		r.Get("/devices", h.devices)
	})
	return r
}

// requireKey checks X-API-Key in constant time.
func requireKey(key string) func(http.Handler) http.Handler {
	return func(next http.Handler) http.Handler {
		return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if subtle.ConstantTimeCompare([]byte(r.Header.Get("X-API-Key")), []byte(key)) != 1 {
				writeError(w, http.StatusUnauthorized, "unauthorized", "missing or invalid X-API-Key")
				return
			}
			next.ServeHTTP(w, r)
		})
	}
}

// cors allows only the configured interface addresses.
func cors(origins []string) func(http.Handler) http.Handler {
	return func(next http.Handler) http.Handler {
		return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			origin := r.Header.Get("Origin")
			w.Header().Add("Vary", "Origin")
			if origin != "" && slices.Contains(origins, origin) {
				w.Header().Set("Access-Control-Allow-Origin", origin)
				if r.Method == http.MethodOptions {
					w.Header().Set("Access-Control-Allow-Methods", "GET, PUT")
					w.Header().Set("Access-Control-Allow-Headers", "Content-Type, X-API-Key")
					w.Header().Set("Access-Control-Max-Age", "600")
				}
			}
			if r.Method == http.MethodOptions {
				w.WriteHeader(http.StatusNoContent)
				return
			}
			next.ServeHTTP(w, r)
		})
	}
}

func writeJSON(w http.ResponseWriter, code int, body any) {
	w.Header().Set("Content-Type", "application/json")
	w.Header().Set("Cache-Control", "no-store")
	w.WriteHeader(code)
	if err := json.NewEncoder(w).Encode(body); err != nil {
		slog.Warn("write response", "error", err)
	}
}

func writeError(w http.ResponseWriter, code int, name, message string) {
	writeJSON(w, code, map[string]any{"error": map[string]string{"code": name, "message": message}})
}

// fail maps an error to a response. Details of internal errors go only to the log.
func fail(w http.ResponseWriter, r *http.Request, err error) {
	var invalid validationError
	switch {
	case errors.As(err, &invalid):
		writeError(w, http.StatusBadRequest, "validation_error", invalid.Error())
	case errors.Is(err, domain.ErrDeviceNotFound):
		writeError(w, http.StatusNotFound, "not_found", "device not found")
	default:
		slog.Error("request failed", "method", r.Method, "path", r.URL.Path, "error", err)
		writeError(w, http.StatusInternalServerError, "internal_error", "internal server error")
	}
}

func (h handler) health(w http.ResponseWriter, r *http.Request) {
	ctx, cancel := context.WithTimeout(r.Context(), 2*time.Second)
	defer cancel()
	status, code := "ok", http.StatusOK
	if err := h.svc.Ping(ctx); err != nil {
		slog.Error("database is not available", "error", err)
		status, code = "unavailable", http.StatusServiceUnavailable
	}
	// A fixed number of digits is easier to parse on a microcontroller.
	serverTime := h.svc.Now().Format("2006-01-02T15:04:05.000Z")
	writeJSON(w, code, map[string]any{"status": status, "server_time": serverTime})
}

func (h handler) submit(w http.ResponseWriter, r *http.Request) {
	in, err := parseMeasurement(w, r, h.svc.Now())
	if err != nil {
		fail(w, r, err)
		return
	}
	res, err := h.svc.Submit(r.Context(), in)
	if err != nil {
		fail(w, r, err)
		return
	}
	code := http.StatusCreated
	if res.Duplicate {
		code = http.StatusOK
	}
	writeJSON(w, code, map[string]any{
		"id": res.ID, "duplicate": res.Duplicate, "valid": res.Valid, "state": res.State, "received_at": res.ReceivedAt.UTC(),
	})
}

func (h handler) history(w http.ResponseWriter, r *http.Request) {
	q, err := parseHistoryQuery(r)
	if err != nil {
		fail(w, r, err)
		return
	}
	list, err := h.svc.History(r.Context(), q)
	if err != nil {
		fail(w, r, err)
		return
	}
	items := make([]measurementDTO, len(list))
	for i, m := range list {
		items[i] = newMeasurementDTO(m)
	}
	writeList(w, items)
}

func (h handler) status(w http.ResponseWriter, r *http.Request) {
	id, err := parseDeviceID(r)
	if err != nil {
		fail(w, r, err)
		return
	}
	st, err := h.svc.Status(r.Context(), id)
	if err != nil {
		fail(w, r, err)
		return
	}
	writeJSON(w, http.StatusOK, newStatusDTO(st))
}

func (h handler) events(w http.ResponseWriter, r *http.Request) {
	id, err := parseDeviceID(r)
	if err != nil {
		fail(w, r, err)
		return
	}
	limit, err := parseLimit(r, 200, 1000)
	if err != nil {
		fail(w, r, err)
		return
	}
	list, err := h.svc.Events(r.Context(), id, limit)
	if err != nil {
		fail(w, r, err)
		return
	}
	items := make([]eventDTO, len(list))
	for i, e := range list {
		items[i] = newEventDTO(e)
	}
	writeList(w, items)
}

func (h handler) thresholds(w http.ResponseWriter, r *http.Request) {
	id, err := parseDeviceID(r)
	if err != nil {
		fail(w, r, err)
		return
	}
	t, err := h.svc.Thresholds(r.Context(), id)
	if err != nil {
		fail(w, r, err)
		return
	}
	writeJSON(w, http.StatusOK, newThresholdsDTO(id, t))
}

func (h handler) updateThresholds(w http.ResponseWriter, r *http.Request) {
	in, err := parseThresholds(w, r)
	if err != nil {
		fail(w, r, err)
		return
	}
	t, err := h.svc.UpdateThresholds(r.Context(), *in.DeviceID, *in.WarningCM, *in.CriticalCM)
	if err != nil {
		fail(w, r, err)
		return
	}
	writeJSON(w, http.StatusOK, newThresholdsDTO(*in.DeviceID, t))
}

func (h handler) devices(w http.ResponseWriter, r *http.Request) {
	list, err := h.svc.Devices(r.Context())
	if err != nil {
		fail(w, r, err)
		return
	}
	items := make([]deviceDTO, len(list))
	for i, d := range list {
		items[i] = deviceDTO{ID: d.Device.ID, Name: d.Device.Name, Online: d.Online, LastSeenAt: utc(d.Device.LastSeenAt), CreatedAt: d.Device.CreatedAt.UTC()}
	}
	writeList(w, items)
}

func writeList[T any](w http.ResponseWriter, items []T) {
	writeJSON(w, http.StatusOK, map[string]any{"items": items, "count": len(items)})
}

func parseLimit(r *http.Request, fallback, max int) (int, error) {
	raw := r.URL.Query().Get("limit")
	if raw == "" {
		return fallback, nil
	}
	n, err := strconv.Atoi(raw)
	if err != nil || n < 1 || n > max {
		return 0, validationError(fmt.Sprintf("limit must be an integer from 1 to %d", max))
	}
	return n, nil
}
