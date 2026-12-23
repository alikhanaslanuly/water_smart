package httpapi_test

import (
	"testing"
	"time"
)

func seqs(body object) []int {
	var out []int
	for _, it := range body["items"].([]any) {
		out = append(out, int(it.(object)["seq"].(float64)))
	}
	return out
}

func sameSeqs(t *testing.T, what string, got []int, want ...int) {
	t.Helper()
	if len(got) != len(want) {
		t.Fatalf("%s: got %v, want %v", what, got, want)
	}
	for i := range got {
		if got[i] != want[i] {
			t.Fatalf("%s: got %v, want %v", what, got, want)
		}
	}
}

// VT-04: history is ordered, unique and can be limited to a period.
func TestVT04History(t *testing.T) {
	e := newEnv(t)
	sameSeqs(t, "empty history", seqs(e.get("/api/v1/measurements")))

	e.clock.Advance(time.Minute)
	at := func(sec int) time.Time { return start.Add(time.Duration(sec) * time.Second) }
	// Delivery order differs from measurement order; 25 s is a sensor failure.
	for _, p := range []object{packet(1, 10, at(5)), packet(4, 13, at(20)), packet(2, 11, at(10)), packet(3, 12, at(15)), packet(5, nil, at(25))} {
		if code, body := e.do("POST", "/api/v1/measurements", deviceKey, p); code != 201 {
			t.Fatalf("got %d %v", code, body)
		}
	}
	other := packet(9, 50, at(12))
	other["device_id"] = "esp32-002"
	e.do("POST", "/api/v1/measurements", deviceKey, other)

	sameSeqs(t, "ordered by time, one device", seqs(e.get("/api/v1/measurements")), 1, 2, 3, 4, 5)
	sameSeqs(t, "newest records, ascending", seqs(e.get("/api/v1/measurements", "limit", "2")), 4, 5)
	sameSeqs(t, "inclusive period", seqs(e.get("/api/v1/measurements", "from", "2026-12-24T10:00:10Z", "to", "2026-12-24T10:00:20Z")), 2, 3, 4)
	sameSeqs(t, "open end", seqs(e.get("/api/v1/measurements", "from", "2026-12-24T10:00:20Z")), 4, 5)
}

func TestVT04DuplicateReturnsTheOriginal(t *testing.T) {
	e := newEnv(t)
	first := e.send(1, 12.4)
	e.clock.Advance(3 * time.Second)

	code, again := e.do("POST", "/api/v1/measurements", deviceKey, packet(1, 25.0, start))
	expect(t, "code", code, 200)
	expect(t, "duplicate", again["duplicate"], true)
	expect(t, "id", again["id"], first["id"])
	expect(t, "received_at", again["received_at"], first["received_at"])
	expect(t, "state is not changed by a different body", again["state"], "NORMAL")
	expect(t, "records", e.count("SELECT count(*) FROM measurements"), 1)
	expect(t, "a repeat is contact", e.status()["last_seen_at"], "2026-12-24T10:00:03Z")

	rebooted := packet(1, 12.5, e.clock.Now())
	rebooted["session_id"] = "s2"
	code, _ = e.do("POST", "/api/v1/measurements", deviceKey, rebooted)
	expect(t, "same seq after reboot", code, 201)
}

func TestVT04RecordedAtIsNeverInTheFuture(t *testing.T) {
	e := newEnv(t)
	code, _ := e.do("POST", "/api/v1/measurements", deviceKey, packet(1, 12, start.Add(8*time.Second)))
	expect(t, "code", code, 201)
	item := e.get("/api/v1/measurements")["items"].([]any)[0].(object)
	expect(t, "measured_at", item["measured_at"], "2026-12-24T10:00:08Z")
	expect(t, "recorded_at", item["recorded_at"], "2026-12-24T10:00:00Z")
	expect(t, "age", e.status()["valid_reading_age_sec"], 0.0)
}

func TestHealthGivesServerTime(t *testing.T) {
	e := newEnv(t)
	code, body := e.do("GET", "/health", "", nil)
	expect(t, "code", code, 200)
	expect(t, "status", body["status"], "ok")
	expect(t, "server_time", body["server_time"], "2026-12-24T10:00:00.000Z")

	e.pool.Close()
	code, body = e.do("GET", "/health", "", nil)
	expect(t, "code without database", code, 503)
	expect(t, "server_time without database", body["server_time"], "2026-12-24T10:00:00.000Z")
}
