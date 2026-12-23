# Backend

Go REST service with PostgreSQL. Contract: [`api/openapi.yaml`](../api/openapi.yaml).

| Folder | Content |
| --- | --- |
| `cmd/api` | Start: configuration, migrations, HTTP server, offline check once a second |
| `internal/httpapi` | Handlers, request validation, keys, CORS |
| `internal/service` | Use cases: submit a packet, status, offline check. Time comes from the `Clock` interface |
| `internal/domain` | Rules without HTTP and SQL: hysteresis, pump, forecast (`Estimator`) |
| `internal/postgres` | SQL. One transaction and one device lock per packet |
| `migrations` | SQL migrations, applied automatically at start |

## Run

With Docker, from the repository root: `docker compose up --build`.

Without Docker (Go 1.26 or newer and PostgreSQL 16 are needed):

```bash
export DATABASE_URL='postgres://drainage:change-me@localhost:5432/drainage?sslmode=disable'
export DEVICE_API_KEY=change-me-device-key ADMIN_API_KEY=change-me-admin-key
cd backend && go run ./cmd/api
```

## Test

The tests need PostgreSQL. Each test creates its own schema and drops it, existing data is not touched. **Without `TEST_DATABASE_URL` or `DATABASE_URL` the database tests are skipped.**

```bash
docker run -d --rm --name drainage-test -e POSTGRES_PASSWORD=test -p 55432:5432 postgres:16-alpine
cd backend
TEST_DATABASE_URL='postgres://postgres:test@localhost:55432/postgres?sslmode=disable' go test -count=1 ./...
docker stop drainage-test
```

In PowerShell set the variable first: `$env:TEST_DATABASE_URL='postgres://postgres:test@localhost:55432/postgres?sslmode=disable'`.

| Test | File |
| --- | --- |
| VT-03 validation and keys | `internal/httpapi/vt03_validation_test.go` |
| VT-04 history and duplicates | `internal/httpapi/vt04_history_test.go` |
| VT-05 hysteresis, one event per transition, outage, late packets | `internal/httpapi/vt05_state_test.go` |

## Requests to try

```bash
DEVICE_API_KEY=change-me-device-key ADMIN_API_KEY=change-me-admin-key
NOW=$(date -u +%Y-%m-%dT%H:%M:%SZ)
curl -i -X POST localhost:8080/api/v1/measurements \
  -H 'Content-Type: application/json' -H "X-API-Key: $DEVICE_API_KEY" \
  -d "{\"device_id\":\"esp32-001\",\"session_id\":\"curl-1\",\"seq\":1,\"water_level_cm\":12.4,\"sensor_ok\":true,\"measured_at\":\"$NOW\"}"
# Repeat the same command within the same terminal without changing NOW: 200 and "duplicate": true

curl 'localhost:8080/api/v1/status?device_id=esp32-001'
curl 'localhost:8080/api/v1/measurements?device_id=esp32-001&limit=10'
curl 'localhost:8080/api/v1/events?device_id=esp32-001'
curl localhost:8080/api/v1/devices
curl localhost:8080/health

curl -X PUT localhost:8080/api/v1/thresholds \
  -H 'Content-Type: application/json' -H "X-API-Key: $ADMIN_API_KEY" \
  -d '{"device_id":"esp32-001","warning_cm":15,"critical_cm":20}'
```
