package httpapi_test

import (
	"sync"
	"testing"
	"time"
)

// VT-05: a rise and a fall create exactly one event per transition.
func TestVT05RiseAndFall(t *testing.T) {
	e := newEnv(t)
	steps := []struct {
		level float64
		state string
		pump  string
	}{
		{12, "NORMAL", "OFF"}, {14.9, "NORMAL", "OFF"},
		{15, "WARNING", "OFF"}, {14.5, "WARNING", "OFF"}, {17, "WARNING", "OFF"},
		{20, "CRITICAL", "ON"}, {19.4, "CRITICAL", "ON"}, {21, "CRITICAL", "ON"},
		{18.9, "WARNING", "ON"}, {19.5, "WARNING", "ON"}, {14, "WARNING", "ON"},
		{13.9, "NORMAL", "OFF"}, {14.8, "NORMAL", "OFF"},
	}
	for i, s := range steps {
		e.clock.Advance(5 * time.Second)
		expect(t, "state in POST", e.send(i, s.level)["state"], s.state)
		st := e.status()
		expect(t, "state in status", st["state"], s.state)
		expect(t, "pump", st["pump"].(object)["state"], s.pump)
		expect(t, "pump mode", st["pump"].(object)["mode"], "simulated")

		// Every packet is repeated: a retry never adds an event.
		if code, _ := e.do("POST", "/api/v1/measurements", deviceKey, packet(i, s.level, e.clock.Now())); code != 200 {
			t.Fatalf("repeat of seq %d: got %d, want 200", i, code)
		}
	}
	expect(t, "events", e.eventTypes(), "ONLINE STATE_WARNING STATE_CRITICAL STATE_WARNING STATE_NORMAL")
}

func TestVT05ParallelPacketsCreateOneEvent(t *testing.T) {
	e := newEnv(t)
	e.send(0, 10)
	const n = 20
	codes := make([]int, 2*n)
	var wg sync.WaitGroup
	for i := range 2 * n {
		wg.Add(1)
		go func() {
			defer wg.Done()
			// Each of 20 packets is sent twice at the same time.
			codes[i], _ = e.do("POST", "/api/v1/measurements", deviceKey, packet(1+i%n, 16, start))
		}()
	}
	wg.Wait()
	created := 0
	for _, c := range codes {
		if c == 201 {
			created++
		} else if c != 200 {
			t.Fatalf("unexpected code %d", c)
		}
	}
	expect(t, "created", created, n)
	expect(t, "records", e.count("SELECT count(*) FROM measurements"), n+1)
	expect(t, "events", e.eventTypes(), "ONLINE STATE_WARNING")
}

func TestVT05FirstPacketsOfNewDeviceInParallel(t *testing.T) {
	e := newEnv(t)
	var wg sync.WaitGroup
	for i := range 10 {
		wg.Add(1)
		go func() {
			defer wg.Done()
			p := packet(i, 21, start)
			p["device_id"] = "new-device"
			if code, body := e.do("POST", "/api/v1/measurements", deviceKey, p); code != 201 {
				t.Errorf("got %d %v", code, body)
			}
		}()
	}
	wg.Wait()
	expect(t, "events", e.count("SELECT count(*) FROM events WHERE device_id = 'new-device'"), 2)
}

func TestVT05LatePacketDoesNotChangeState(t *testing.T) {
	e := newEnv(t)
	e.clock.Advance(time.Minute)
	e.send(10, 12)
	code, body := e.do("POST", "/api/v1/measurements", deviceKey, packet(3, 21, start.Add(20*time.Second)))
	expect(t, "code", code, 201)
	expect(t, "state", body["state"], "NORMAL")
	expect(t, "level", e.status()["level_cm"], 12.0)
	expect(t, "events", e.eventTypes(), "ONLINE")
	expect(t, "stored", len(e.get("/api/v1/measurements")["items"].([]any)), 2)
}

// Wi-Fi outage: OFFLINE once, buffered readings delivered in order, ONLINE once.
func TestVT05OutageAndRecovery(t *testing.T) {
	e := newEnv(t)
	e.send(0, 16)

	e.clock.Advance(15 * time.Second)
	e.checkOffline()
	st := e.status()
	expect(t, "online at exactly 15 s", st["online"], true)
	expect(t, "state at exactly 15 s", st["state"], "WARNING")

	e.clock.Advance(time.Second)
	e.checkOffline()
	e.checkOffline()
	st = e.status()
	expect(t, "online", st["online"], false)
	expect(t, "state", st["state"], "NO_DATA")
	expect(t, "last known state", st["last_known_state"], "WARNING")
	expect(t, "last level is kept", st["level_cm"], 16.0)
	expect(t, "age", st["valid_reading_age_sec"], 16.0)
	expect(t, "pump", st["pump"].(object)["state"], "INHIBITED")
	expect(t, "trend reason", st["trend"].(object)["unavailable_reason"], "Device is offline")

	e.clock.Advance(44 * time.Second)
	for i := 1; i <= 12; i++ {
		level := 16 + float64(i)*0.4 // crosses 20 cm at i = 10
		if code, body := e.do("POST", "/api/v1/measurements", deviceKey, packet(i, level, start.Add(time.Duration(i)*5*time.Second))); code != 201 {
			t.Fatalf("got %d %v", code, body)
		}
	}
	st = e.status()
	expect(t, "online again", st["online"], true)
	expect(t, "state again", st["state"], "CRITICAL")
	expect(t, "pump again", st["pump"].(object)["state"], "ON")
	expect(t, "records", e.count("SELECT count(*) FROM measurements"), 13)
	expect(t, "ONLINE events", e.count("SELECT count(*) FROM events WHERE type = 'ONLINE'"), 2)
	expect(t, "OFFLINE events", e.count("SELECT count(*) FROM events WHERE type = 'OFFLINE'"), 1)
	expect(t, "CRITICAL events", e.count("SELECT count(*) FROM events WHERE type = 'STATE_CRITICAL'"), 1)
}

// A gap that ends before the background check has run is still recorded.
func TestVT05OutageBetweenChecks(t *testing.T) {
	e := newEnv(t)
	e.send(0, 10)
	e.clock.Advance(16 * time.Second)
	e.send(1, 10)
	e.checkOffline()
	expect(t, "events", e.eventTypes(), "ONLINE OFFLINE ONLINE")
}

// The board stays online but the sensor is disconnected.
func TestVT05SensorFailureWhileOnline(t *testing.T) {
	e := newEnv(t)
	e.send(0, 21)
	for i := 1; i <= 4; i++ {
		e.clock.Advance(5 * time.Second)
		e.send(i, nil)
		e.checkOffline()
	}
	st := e.status()
	expect(t, "online", st["online"], true)
	expect(t, "state", st["state"], "NO_DATA")
	expect(t, "last known state", st["last_known_state"], "CRITICAL")
	expect(t, "latest_sensor_ok", st["latest_sensor_ok"], false)
	expect(t, "pump", st["pump"].(object)["state"], "INHIBITED")

	// Hysteresis and the pump command continue from the state before the failure.
	e.clock.Advance(5 * time.Second)
	expect(t, "state after repair", e.send(5, 19.5)["state"], "CRITICAL")
	e.clock.Advance(5 * time.Second)
	e.send(6, 17)
	expect(t, "pump after repair", e.status()["pump"].(object)["state"], "ON")
	expect(t, "events", e.eventTypes(), "ONLINE STATE_CRITICAL STATE_WARNING")
}

func TestStatusForecast(t *testing.T) {
	e := newEnv(t)
	st := e.status()
	expect(t, "never reported", st["state"], "NO_DATA")
	expect(t, "no level", st["level_cm"], nil)

	for i := range 7 {
		e.clock.Advance(5 * time.Second)
		e.send(i, 10+0.5*float64(i)) // 6 cm/min
		trend := e.status()["trend"].(object)
		if i < 5 {
			expect(t, "reason", trend["unavailable_reason"], "Not enough valid readings yet")
		}
	}
	trend := e.status()["trend"].(object)
	expect(t, "rate", trend["rate_cm_per_min"], 6.0)
	expect(t, "eta from 13 to 20 cm", trend["eta_to_critical_sec"], 70.0)
	expect(t, "reason", trend["unavailable_reason"], nil)
}

func TestDevices(t *testing.T) {
	e := newEnv(t)
	e.send(0, 10)
	_, body := e.do("GET", "/api/v1/devices", "", nil)
	d := body["items"].([]any)[0].(object)
	expect(t, "id", d["id"], device)
	expect(t, "name", d["name"], "Laboratory vessel")
	expect(t, "online", d["online"], true)
}
