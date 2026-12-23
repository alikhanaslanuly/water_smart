package httpapi_test

import (
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

// VT-03: field validation and authorisation of every write endpoint.
func TestVT03RejectedMeasurements(t *testing.T) {
	e := newEnv(t)
	with := func(field string, value any) object {
		p := packet(1, 12.4, start)
		p[field] = value
		return p
	}
	without := func(field string) object {
		p := packet(1, 12.4, start)
		delete(p, field)
		return p
	}
	cases := []struct {
		name string
		key  string
		body any
		code int
		text string
	}{
		{"no key", "", packet(1, 12.4, start), 401, "X-API-Key"},
		{"wrong key", "nope", packet(1, 12.4, start), 401, "X-API-Key"},
		{"admin key", adminKey, packet(1, 12.4, start), 401, "X-API-Key"},
		{"empty body", deviceKey, "", 400, "not valid JSON"},
		{"broken JSON", deviceKey, `{"device_id":`, 400, "not valid JSON"},
		{"array", deviceKey, `[]`, 400, "JSON object"},
		{"null", deviceKey, `null`, 400, "device_id is required"},
		{"two objects", deviceKey, `{} {}`, 400, "one JSON object"},
		{"too large", deviceKey, `{"device_id":"` + strings.Repeat("a", 17<<10) + `"}`, 400, "16 KiB"},
		{"no device_id", deviceKey, without("device_id"), 400, "device_id is required"},
		{"empty device_id", deviceKey, with("device_id", ""), 400, "device_id is required"},
		{"bad characters", deviceKey, with("device_id", "esp32 001"), 400, "device_id must be"},
		{"long device_id", deviceKey, with("device_id", strings.Repeat("a", 65)), 400, "device_id must be"},
		{"numeric device_id", deviceKey, with("device_id", 5), 400, "device_id has a wrong type"},
		{"no session_id", deviceKey, without("session_id"), 400, "session_id is required"},
		{"no seq", deviceKey, without("seq"), 400, "seq is required"},
		{"negative seq", deviceKey, with("seq", -1), 400, "seq must be"},
		{"fractional seq", deviceKey, with("seq", 1.5), 400, "seq has a wrong type"},
		{"seq as text", deviceKey, with("seq", "1"), 400, "seq has a wrong type"},
		{"no sensor_ok", deviceKey, without("sensor_ok"), 400, "sensor_ok is required"},
		{"sensor_ok as number", deviceKey, with("sensor_ok", 1), 400, "sensor_ok has a wrong type"},
		{"no level with sensor_ok", deviceKey, without("water_level_cm"), 400, "water_level_cm is required"},
		{"null level with sensor_ok", deviceKey, with("water_level_cm", nil), 400, "water_level_cm is required"},
		{"level as text", deviceKey, with("water_level_cm", "12.4"), 400, "water_level_cm has a wrong type"},
		{"no measured_at", deviceKey, without("measured_at"), 400, "measured_at is required"},
		{"measured_at not a time", deviceKey, with("measured_at", "yesterday"), 400, "RFC 3339"},
		{"local time zone", deviceKey, with("measured_at", "2026-12-24T15:00:00+05:00"), 400, "UTC"},
		{"clock ahead", deviceKey, with("measured_at", start.Add(11*time.Second)), 400, "ahead"},
		{"clock not set", deviceKey, with("measured_at", "1970-01-01T00:00:10Z"), 400, "24 h"},
	}
	for _, c := range cases {
		t.Run(c.name, func(t *testing.T) {
			code, body := e.do("POST", "/api/v1/measurements", c.key, c.body)
			if code != c.code {
				t.Fatalf("got %d %v, want %d", code, body, c.code)
			}
			if msg := body["error"].(object)["message"].(string); !strings.Contains(msg, c.text) {
				t.Fatalf("message %q does not contain %q", msg, c.text)
			}
		})
	}
	expect(t, "stored records", e.count("SELECT count(*) FROM measurements"), 0)
	expect(t, "contact after rejected packets", e.status()["online"], false)
}

func TestVT03InvalidReadingsAreStoredButIgnored(t *testing.T) {
	e := newEnv(t)
	e.send(1, 12.4)
	for i, level := range []any{nil, -0.5, 400.5} {
		e.clock.Advance(time.Second)
		body := e.send(2+i, level)
		expect(t, "valid", body["valid"], false)
		expect(t, "state", body["state"], "NORMAL")
		st := e.status()
		expect(t, "level", st["level_cm"], 12.4)
		expect(t, "latest_sensor_ok", st["latest_sensor_ok"], false)
	}
	for _, it := range e.get("/api/v1/measurements")["items"].([]any)[1:] {
		expect(t, "history level", it.(object)["level_cm"], nil)
		expect(t, "history valid", it.(object)["valid"], false)
	}
	expect(t, "events", e.eventTypes(), "ONLINE")
}

func TestVT03Thresholds(t *testing.T) {
	e := newEnv(t)
	body := func(w, c any) object { return object{"device_id": device, "warning_cm": w, "critical_cm": c} }
	cases := []struct {
		name string
		key  string
		body any
		code int
	}{
		{"no key", "", body(12, 18), 401},
		{"device key", deviceKey, body(12, 18), 401},
		{"zero warning", adminKey, body(0, 18), 400},
		{"negative warning", adminKey, body(-1, 18), 400},
		{"equal", adminKey, body(15, 15), 400},
		{"reversed", adminKey, body(20, 15), 400},
		{"too high", adminKey, body(15, 401), 400},
		{"text", adminKey, body("12", 18), 400},
		{"missing critical", adminKey, object{"device_id": device, "warning_cm": 12}, 400},
		{"unknown device", adminKey, object{"device_id": "nobody", "warning_cm": 12, "critical_cm": 18}, 404},
	}
	for _, c := range cases {
		t.Run(c.name, func(t *testing.T) {
			if code, resp := e.do("PUT", "/api/v1/thresholds", c.key, c.body); code != c.code {
				t.Fatalf("got %d %v, want %d", code, resp, c.code)
			}
			saved := e.get("/api/v1/thresholds")
			expect(t, "warning", saved["warning_cm"], 15.0)
			expect(t, "critical", saved["critical_cm"], 20.0)
		})
	}
	code, saved := e.do("PUT", "/api/v1/thresholds", adminKey, body(12, 18))
	expect(t, "code", code, 200)
	expect(t, "warning", saved["warning_cm"], 12.0)
	expect(t, "new limit is used", e.send(1, 13.0)["state"], "WARNING")
}

func TestVT03Queries(t *testing.T) {
	e := newEnv(t)
	cases := map[string]int{
		"/api/v1/status":                                      400,
		"/api/v1/status?device_id=a%20b":                      400,
		"/api/v1/status?device_id=nobody":                     404,
		"/api/v1/events?device_id=nobody":                     404,
		"/api/v1/thresholds?device_id=nobody":                 404,
		"/api/v1/measurements?device_id=nobody":               404,
		"/api/v1/measurements?device_id=esp32-001&limit=0":    400,
		"/api/v1/measurements?device_id=esp32-001&limit=5001": 400,
		"/api/v1/measurements?device_id=esp32-001&from=x":     400,
		"/api/v1/measurements?device_id=esp32-001&from=2026-12-24T11:00:00Z&to=2026-12-24T10:00:00Z": 400,
		"/api/v1/nothing": 404,
		"/health":         200,
		"/api/v1/devices": 200,
	}
	for path, want := range cases {
		if code, body := e.do("GET", path, "", nil); code != want {
			t.Errorf("GET %s: got %d %v, want %d", path, code, body, want)
		}
	}
}

func TestCORSAllowsOnlyTheInterface(t *testing.T) {
	e := newEnv(t)
	for origin, want := range map[string]string{uiOrigin: uiOrigin, "http://evil.example": ""} {
		req := httptest.NewRequest(http.MethodOptions, "/api/v1/thresholds", nil)
		req.Header.Set("Origin", origin)
		req.Header.Set("Access-Control-Request-Method", "PUT")
		rec := httptest.NewRecorder()
		e.api.ServeHTTP(rec, req)
		expect(t, "preflight code", rec.Code, 204)
		expect(t, "allowed origin for "+origin, rec.Header().Get("Access-Control-Allow-Origin"), want)
	}
}
