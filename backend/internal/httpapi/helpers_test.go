package httpapi_test

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"github.com/jackc/pgx/v5/stdlib"

	"github.com/alikhanaslanuly/water_smart/backend/internal/domain"
	"github.com/alikhanaslanuly/water_smart/backend/internal/httpapi"
	"github.com/alikhanaslanuly/water_smart/backend/internal/postgres"
	"github.com/alikhanaslanuly/water_smart/backend/internal/service"
	"github.com/alikhanaslanuly/water_smart/backend/migrations"
)

const (
	deviceKey = "test-device-key"
	adminKey  = "test-admin-key"
	device    = "esp32-001"
	uiOrigin  = "http://localhost:5173"
)

var start = time.Date(2026, 12, 24, 10, 0, 0, 0, time.UTC)

type fakeClock struct {
	mu  sync.Mutex
	now time.Time
}

func (c *fakeClock) Now() time.Time {
	c.mu.Lock()
	defer c.mu.Unlock()
	return c.now
}

func (c *fakeClock) Advance(d time.Duration) {
	c.mu.Lock()
	defer c.mu.Unlock()
	c.now = c.now.Add(d)
}

type env struct {
	t     *testing.T
	api   http.Handler
	svc   *service.Service
	clock *fakeClock
	pool  *pgxpool.Pool
}

// newEnv runs the real handlers on a real PostgreSQL. Every test gets its own schema,
// which is dropped afterwards, so existing data in the database is never touched.
func newEnv(t *testing.T) *env {
	t.Helper()
	dsn := os.Getenv("TEST_DATABASE_URL")
	if dsn == "" {
		dsn = os.Getenv("DATABASE_URL")
	}
	if dsn == "" {
		t.Skip("set TEST_DATABASE_URL to run the PostgreSQL tests")
	}
	ctx := context.Background()
	admin, err := pgx.Connect(ctx, dsn)
	if err != nil {
		t.Fatalf("connect: %v", err)
	}
	schema := fmt.Sprintf("test_%d", time.Now().UnixNano())
	if _, err := admin.Exec(ctx, "CREATE SCHEMA "+schema); err != nil {
		t.Fatalf("create schema: %v", err)
	}
	cfg, err := pgxpool.ParseConfig(dsn)
	if err != nil {
		t.Fatal(err)
	}
	cfg.ConnConfig.RuntimeParams["search_path"] = schema
	pool, err := pgxpool.NewWithConfig(ctx, cfg)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() {
		pool.Close()
		_, _ = admin.Exec(ctx, "DROP SCHEMA "+schema+" CASCADE")
		_ = admin.Close(ctx)
	})
	db := stdlib.OpenDBFromPool(pool)
	defer db.Close()
	if err := migrations.Up(ctx, db); err != nil {
		t.Fatal(err)
	}
	clock := &fakeClock{now: start}
	svc := service.New(postgres.New(pool), clock, domain.NewLinearEstimator(), 15*time.Second)
	api := httpapi.New(svc, httpapi.Options{DeviceKey: deviceKey, AdminKey: adminKey, CORSOrigins: []string{uiOrigin}})
	return &env{t: t, api: api, svc: svc, clock: clock, pool: pool}
}

type object = map[string]any

func (e *env) do(method, path, key string, body any) (int, object) {
	e.t.Helper()
	var payload []byte
	switch b := body.(type) {
	case nil:
	case string:
		payload = []byte(b)
	default:
		payload, _ = json.Marshal(b)
	}
	req := httptest.NewRequest(method, path, bytes.NewReader(payload))
	if key != "" {
		req.Header.Set("X-API-Key", key)
	}
	rec := httptest.NewRecorder()
	e.api.ServeHTTP(rec, req)
	var out object
	if err := json.Unmarshal(rec.Body.Bytes(), &out); err != nil {
		e.t.Errorf("%s %s: response is not JSON: %q", method, path, rec.Body.String())
	}
	return rec.Code, out
}

func packet(seq int, level any, at time.Time) object {
	p := object{"device_id": device, "session_id": "s1", "seq": seq, "sensor_ok": level != nil, "measured_at": at.Format(time.RFC3339Nano)}
	if level != nil {
		p["water_level_cm"] = level
	}
	return p
}

// send posts a reading measured now and expects it to be new.
func (e *env) send(seq int, level any) object {
	e.t.Helper()
	code, body := e.do("POST", "/api/v1/measurements", deviceKey, packet(seq, level, e.clock.Now()))
	if code != http.StatusCreated {
		e.t.Fatalf("seq %d: got %d %v, want 201", seq, code, body)
	}
	return body
}

func (e *env) get(path string, params ...string) object {
	e.t.Helper()
	q := url.Values{"device_id": {device}}
	for i := 0; i < len(params); i += 2 {
		q.Set(params[i], params[i+1])
	}
	code, body := e.do("GET", path+"?"+q.Encode(), "", nil)
	if code != http.StatusOK {
		e.t.Fatalf("GET %s: got %d %v", path, code, body)
	}
	return body
}

func (e *env) status() object { e.t.Helper(); return e.get("/api/v1/status") }

// eventTypes returns event types from oldest to newest.
func (e *env) eventTypes() string {
	e.t.Helper()
	items := e.get("/api/v1/events")["items"].([]any)
	types := make([]string, len(items))
	for i, it := range items {
		types[len(items)-1-i] = it.(object)["type"].(string)
	}
	return strings.Join(types, " ")
}

func (e *env) checkOffline() {
	e.t.Helper()
	if err := e.svc.CheckOffline(context.Background()); err != nil {
		e.t.Fatal(err)
	}
}

func (e *env) count(query string) int {
	e.t.Helper()
	var n int
	if err := e.pool.QueryRow(context.Background(), query).Scan(&n); err != nil {
		e.t.Fatal(err)
	}
	return n
}

func expect(t *testing.T, what string, got, want any) {
	t.Helper()
	if got != want {
		t.Errorf("%s: got %v, want %v", what, got, want)
	}
}
