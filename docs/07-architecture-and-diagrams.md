# 07. System Architecture and Diagrams

Source: Unified Diploma Project Report, Section 7 and Appendices A–B (contract revised to v1.1).

The diagram set separates **scope** (context), **user goals** (use cases) and **internal modules** (components). Each figure is rendered from an editable source in [`diagrams/`](diagrams/):

| Diagram | Editable source | Export |
| --- | --- | --- |
| System context | [`system-context.dot`](diagrams/system-context.dot) · [`.puml`](diagrams/system-context.puml) | [PNG](assets/system-context.png) · [SVG](assets/system-context.svg) |
| Use cases | [`use-case.dot`](diagrams/use-case.dot) · [`.puml`](diagrams/use-case.puml) | [PNG](assets/use-case.png) · [SVG](assets/use-case.svg) |
| Components (draft) | [`component.dot`](diagrams/component.dot) · [`.puml`](diagrams/component.puml) | [PNG](assets/component.png) · [SVG](assets/component.svg) |

The PNG/SVG files are generated from the `.dot` files (`dot -Tpng -Gdpi=150 <name>.dot -o ../assets/<name>.png`). The `.puml` files describe the same model in PlantUML notation. Diagrams are design artefacts, **not** screenshots of deployed components.

**Current set, 24 Dec 2026.** It shows the current state of the code; dashed boxes are planned or optional.

| Diagram | Editable source | Export | Implementation |
| --- | --- | --- | --- |
| System context | [`arch-context.puml`](diagrams/arch-context.puml) | [PNG](assets/arch-context.png) · [SVG](assets/arch-context.svg) | [01](01-project-proposal.md) |
| Use cases | [`arch-use-case.puml`](diagrams/arch-use-case.puml) | [PNG](assets/arch-use-case.png) · [SVG](assets/arch-use-case.svg) | `frontend/src/pages`, `api/openapi.yaml` |
| Components | [`arch-component.puml`](diagrams/arch-component.puml) | [PNG](assets/arch-component.png) · [SVG](assets/arch-component.svg) | `backend/internal`, `iot/firmware`, `frontend/src` |
| Deployment | [`arch-deployment.puml`](diagrams/arch-deployment.puml) | [PNG](assets/arch-deployment.png) · [SVG](assets/arch-deployment.svg) | `docker-compose.yml` |
| Water-level states | [`arch-state.puml`](diagrams/arch-state.puml) | [PNG](assets/arch-state.png) · [SVG](assets/arch-state.svg) | `backend/internal/domain/domain.go` |
| Delivery and outage | [`arch-sequence.puml`](diagrams/arch-sequence.puml) | [PNG](assets/arch-sequence.png) · [SVG](assets/arch-sequence.svg) | `backend/internal/service`, `iot/firmware` |
| Data model | [`arch-er.puml`](diagrams/arch-er.puml) | [PNG](assets/arch-er.png) · [SVG](assets/arch-er.svg) | `backend/migrations` |

Export: `plantuml -tsvg -o ../assets docs/diagrams/arch-*.puml`.

## 1. Overall data path and ownership

| Layer | Owner | Responsibility |
| --- | --- | --- |
| Device / simulator | Alikhan | Measurement, optional median-of-5 filter, range plausibility, `device_id` + `session_id` + increasing `seq`, bounded upload buffer |
| Backend | Bekarys | Validates packet and API key, records server-receipt time, stores measurements, derives state, serves REST endpoints |
| Frontend | Nursultan | Requests status, history, events, thresholds; **never** computes its own alarm state |

## 2. System context diagram

![System context](assets/system-context.png)

- Participants: **Operator**, **Administrator**, **ESP32 sensor node or simulator**.
- A local Wi-Fi segment carries JSON measurements; read and configuration interactions come from the dashboard.
- The pump is **optional and simulated**; the drawing does not authorise physical actuation.
- Maps to FR-01 (device), FR-15 (admin), FR-06–FR-09 (operator).

## 3. Use case diagram

![Use cases](assets/use-case.png)

- **Operator:** check level and freshness → inspect warning or history → consult event log or device page.
- **Administrator:** changes thresholds through an authenticated path; can inspect device health.
- **Device:** submits measurements; has no access to admin controls.
- Maps to FR-01, FR-05–FR-10, FR-15. The optional trend cannot be mistaken for a primary safety alarm.

## 4. Component diagram (draft)

![Components](assets/component.png)

| Component | Role |
| --- | --- |
| HTTP handlers + API-key middleware | Receive REST requests, authenticate writes |
| Validation + deduplication | Check structure and uniqueness |
| Threshold state + event logging | Record state transitions |
| Connectivity & validity status | Decide whether data are current and valid |
| Trend estimation (advisory) | Uses recent valid observations only |
| Simulated pump | ON, OFF or INHIBITED from the state and freshness (D-15); no physical output |
| Repository | Owns SQL persistence and migrations |
| PostgreSQL | `devices`, `thresholds`, `measurements`, `events` |

The separation allows unit tests of state logic **without** hardware or a database.

### Alignment of requirements, scenarios, components, data and API

| Function | Requirements | Scenario | Components | Data | Endpoint |
| --- | --- | --- | --- | --- | --- |
| Submit telemetry | FR-01, FR-02, FR-12, FR-13, FR-14 | Submit measurement (device) | Firmware/simulator → HTTP handlers → Validation & deduplication | `measurements` | `POST /api/v1/measurements` |
| Current level and freshness | FR-06, FR-08, FR-09 | UC-01 | Dashboard, Connectivity & validity status | `measurements`, `devices`, `thresholds` | `GET /api/v1/status` |
| History | FR-03, FR-07 | UC-02 | Repository | `measurements` | `GET /api/v1/measurements` |
| Events and warnings | FR-04, FR-05 | UC-03 | Threshold state & event logging | `events` | `GET /api/v1/events` |
| Device and sensor health | FR-09, NFR-09 | UC-04 | Connectivity & validity status | `devices`, `measurements.valid` | `GET /api/v1/status`, `GET /api/v1/devices` |
| Threshold configuration | FR-04, FR-15 | UC-05 | HTTP handlers (authenticated), threshold form | `thresholds` | `GET`/`PUT /api/v1/thresholds` |
| Trend estimate (optional) | FR-10 | View trend estimate | Trend estimation | valid `measurements` | `trend` in `GET /api/v1/status` |
| Pump simulation | FR-11 | Context diagram | State service | `devices.pump_on` | `pump` in `GET /api/v1/status` |

## 5. Relational model

| Entity | Core attributes | Integrity rule |
| --- | --- | --- |
| `devices` | id, name, created_at, online, last_seen_at, last_recorded_at, latest_sensor_ok, last_valid_at, last_valid_level_cm, last_known_state, pump_on | One persistent identifier per logical sensor node; the row also holds the current state and is locked while a packet is processed |
| `thresholds` | device_id, warning_cm, critical_cm, updated_at | One per device; critical > warning > 0 |
| `measurements` | id, device_id, session_id, seq, level_cm (nullable), raw_level_cm (nullable), valid, measured_at, received_at, recorded_at | Device FK; **unique (device_id, session_id, seq)** |
| `events` | id, device_id, type, from_state, to_state, level_cm, measurement_id, occurred_at, created_at | One event per change; state events link to the reading |

Index: `(device_id, recorded_at DESC)` for recent-history queries.

## 6. Failure sequence (Wi-Fi drop)

1. The browser may still hold the last accepted reading.
2. After the **15 s** timeout the server reports **OFFLINE**, keeps the last valid timestamp, and the old level is not called current.
3. After reconnection retransmitted packets are deduplicated; new contact restores ONLINE independently of whether the latest sensor value is valid.
4. Both `received_at` and `measured_at` are stored, so buffered messages are not taken for new observations.

## 7. REST API contract v1.1

The contract is [`api/openapi.yaml`](../api/openapi.yaml): base path `/api/v1`, JSON, UTC timestamps, examples for every case. If this page and the file differ, the file is right. The service in `backend/` implements it. Decisions D-01 to D-16 and their reasons are in [05](05-technology-comparison.md#4-contract-and-semantics-decisions).

| Endpoint | Key | Purpose |
| --- | --- | --- |
| `POST /api/v1/measurements` | device | Submit one packet; 201 new, 200 duplicate |
| `GET /api/v1/measurements` | none | History: `device_id`, `from`, `to`, `limit` up to 5000 (default 1000), ascending by `recorded_at` |
| `GET /api/v1/status` | none | Level, state, freshness, connectivity, forecast, simulated pump |
| `GET /api/v1/events` | none | State and connectivity events, newest first |
| `GET /api/v1/thresholds` | none | Thresholds of a device |
| `PUT /api/v1/thresholds` | admin | Change thresholds; `critical > warning > 0` |
| `GET /api/v1/devices` | none | Registered devices |
| `GET /health` | none | Health check and `server_time` for D-06 |

Errors have the form `{"error":{"code":"validation_error","message":"device_id is required"}}` with 400, 401, 404 or 500.

**Changed since the first v1.1 text on this page:** `duplicate` and `valid` in the answer to a packet (D-07); `raw_level_cm` (D-09); `last_known_state`, `trend.unavailable_reason` and `pump` in the status; `from`, `to`, `session_id`, `seq`, `measured_at`, `received_at` in history (D-14); `server_time` in health (D-06); `occurred_at` in events; `rate_cm_per_min` can be `null`.

### How a packet is processed

All steps run in one transaction that holds the lock of the device row, so two parallel packets of one device cannot create two events.

1. Check the key, the fields and the clock.
2. Lock the device row.
3. Insert the measurement. If the packet already exists, only the contact time changes.
4. Update contact; write ONLINE if the device was offline.
5. If the packet is late or invalid, stop here (D-05).
6. Compute the state with hysteresis and the pump command; write one event if the state changed.

## 8. Field semantics

| Field | Type / units | Rule |
| --- | --- | --- |
| `device_id` | string, 1–64 chars | Letters, digits, hyphen, underscore |
| `session_id` | string, 1–64 chars | New value at every device boot; makes `seq` unique per session (D-02) |
| `seq` | non-negative integer | Increases within a session |
| `water_level_cm` | number, cm | Required when `sensor_ok=true`. Outside 0–400 the record is stored as invalid |
| `raw_level_cm` | number, cm, optional | Unfiltered level (D-09) |
| `sensor_ok` | boolean | `false` samples are excluded from state and trend |
| `measured_at` | RFC 3339 UTC | Source time, at most 10 s ahead of the server and 24 h old |
| `received_at` | server UTC | Connectivity and delivery delay |
| `recorded_at` | UTC, server-derived | `min(measured_at, received_at)`; order, freshness, trend |
| `valid` | boolean, server-derived | `sensor_ok` and a level within 0–400 cm |
| `last_valid_at` | UTC, server-derived | `recorded_at` of the latest valid measurement |
| `latest_sensor_ok` | boolean | `valid` of the newest packet |
| `valid_reading_age_sec` | integer | Age of the latest valid reading |
| `last_known_state` | state or null | State after the latest valid reading |

## 9. Security boundary

Key-based protection (`X-API-Key`) is adequate **only** for a trusted local demonstration (NFR-10). The device key and the admin key are different and each opens one endpoint only. Browser access is limited by CORS to the address of the interface. Public hosting would need transport encryption and stronger device identity; the browser must never hold the device-ingestion key.
