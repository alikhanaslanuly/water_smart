# 05. Technology Comparison and Architecture Decision Records

Source: Unified Diploma Project Report, Section 5.

Alternatives are compared by **integration overhead and requirement fit**, not by unsupported benchmark scores. A technical choice does **not** mean its implementation has passed tests.

## 1. Comparison table

| Decision | Selected | Alternative A | Alternative B | Rationale and trade-off |
| --- | --- | --- | --- | --- |
| **ADR-01 Backend** | Go + net/http/chi | Node.js + Express | Python + FastAPI | Go: static typing, clear handler/service/repository boundaries. Node: asynchronous I/O. FastAPI: automatic API documentation [T17–T19] |
| **ADR-02 Storage** | PostgreSQL | PostgreSQL + TimescaleDB | InfluxDB 3 | PostgreSQL: explicit device/event relations, transactions and indexes are adequate at prototype scale. Timescale optimises partitioned time-series; Influx is purpose-built for telemetry [T14–T16] |
| **ADR-03 Transport** | HTTP REST/JSON | MQTT publish/subscribe | WebSocket | HTTP: repeatable POST and status-code tests with one local device. MQTT suits broker-based fleets; WebSocket suits push UI but is unnecessary for uploads [T20] |
| **ADR-04 Controller** | ESP32 (Wi-Fi) | Arduino Uno R3 + Wi-Fi module | Raspberry Pi Pico W | ESP32: integrated Wi-Fi. Uno R3 needs an added connection path; Pico W is viable. Board revision and IO levels must be checked [T1–T3] |
| **ADR-05 Frontend** | React + TypeScript | Vue + TypeScript | Angular | Preserves the existing component concept and typed API responses. Vue and Angular both support typed apps; no performance advantage is claimed [T9–T11] |
| **ADR-06 Sensor** | Ultrasonic: JSN-SR04T for the first stand, A02YYUW as an upgrade | Contact-type sensor | Discrete float switch | Ultrasonic distance supports continuous level history. Models are compared in [12](12-hardware.md); calibration needs hardware evidence |
| **ADR-07 Archive data** | Separate table and endpoint | One table with live measurements | Show the source files only | A river level can never be taken for the level in the vessel; costs one more table and endpoint |
| **ADR-08 Explanation text** | Language model explains facts computed by the server, optional | Train our own model | Template text only | About 1,400 rows are not enough for training; the template stays as the fallback |

## 2. Decision record details

### ADR-01 · Go server
- **Status:** implemented in `backend/` (Go, `net/http` + chi, pgx). Supports FR-02–FR-05, FR-09, FR-14, NFR-04.
- Internal organisation: HTTP handlers → services (validation, state, freshness, trend) → repository.
- Switching to FastAPI would improve automatic interactive docs but force rework of the planned Go module.

### ADR-02 · PostgreSQL
- **Status:** implemented, migrations in `backend/migrations/`.
- Devices, per-device thresholds, measurements and events need referential integrity; composite `(device_id, session_id, seq)` uniqueness (D-02) prevents retry duplicates.
- A time-series extension becomes relevant only after real retention and query-volume measurements.

### ADR-03 · REST over local Wi-Fi
- **Status:** implemented for the API, the simulator and the [firmware](../iot/firmware/README.md) (DIP-20). The firmware has not run on a real board yet.
- One packet carries identity, units, sensor flag, sequence and time.
- Retry policy, authentication, request size and duplicate handling must be tested.
- For any public network, transport encryption and stronger device identity are required.

### ADR-04 · ESP32
- **Status:** pins, wiring and voltage levels are defined in [12](12-hardware.md#3-wiring); the bought board is still **unverified**.
- **Interview input (E-03 Q1–Q2):** ESP32 is suitable for an educational project; confirm exact board, power requirements and sensor compatibility; ESP32 uses 3.3 V logic, so the sensor output voltage must be checked.
- A classic ESP32 datasheet describes integrated 2.4 GHz Wi-Fi [T1]; pinout, power and sensor voltage compatibility of the purchased module must be established before wiring.

### ADR-05 · React with TypeScript
- **Status:** five views connected to API v1.1, mock data only in the demo mode (see [08-ux-prototype.md](08-ux-prototype.md)).
- Planned typed components: `StatusBadge`, `TankGauge`, `LevelChart`, `EventsTable`, `DeviceStatus`, `ThresholdForm`.
- Compile-time typing cannot guarantee live JSON is correct → runtime error states are essential.

### ADR-06 · Ultrasonic sensing
- **Status:** A02YYUW recommended after a comparison of three models, JSN-SR04T V3.0 as the spare: [12](12-hardware.md#1-choice-of-the-sensor). Final when the part is bought and measured (DIP-31).
- **Update, 25 Dec 2026:** A02YYUW was not found in local shops and mail takes 20 to 40 working days, so the first stand uses JSN-SR04T. The cost is a blind zone of about 25 cm, a wider vessel and a voltage divider. Prices: [12, section 5](12-hardware.md#5-parts-and-prices).
- **Interview input (E-03 Q2):** consider minimum measurement distance, mounting position and interference from the water surface or surroundings.
- Water height is **not** the distance reported by the transducer:

  `measured level = calibrated reference height − measured air-gap distance`

- Smoothing and range filtering must be evaluated against original readings; no sensor MAE is known yet.

### ADR-07 · Archive data apart from live data
- **Status:** proposed on 24 Dec 2026, not implemented. Supports FR-16, NFR-09.
- Planned table `archive_levels` with the key `(post_code, observed_at)`, the source and the import time; planned endpoint `GET /api/v1/archive`.
- Archive rows never reach the state service, so they cannot raise an alarm or make a device look online.
- The source files stay outside the repository until their terms of use are confirmed (R-16).

### ADR-08 · Language model as an optional explanation
- **Status:** proposed on 24 Dec 2026, not implemented. Supports FR-17, NFR-12.
- The server computes the facts, for example the largest rise and its date. The model only turns them into a short text.
- Every number of the text is compared with the facts. If one does not match, or the service does not answer, the template text is shown.
- The model has no access to thresholds, states or the pump. The text is labelled as AI-generated. The API key stays on the server.
- Forecasts are not requested from the model. On the archive even a linear trend is worse than "same as today": [archive_baseline](../experiments/archive_baseline/README.md).

## 3. Integration consequences

A **versioned OpenAPI contract** [T13], [`api/openapi.yaml`](../api/openapi.yaml), is the control point between the three owners:

- The device and the simulator produce identical field names.
- Only the **backend** derives the official water state.
- The frontend must not recompute thresholds from a raw value when the backend reports `NO_DATA`.
- Changes to offline rules, validity flags or time handling require a jointly reviewed contract revision and corresponding tests.

## 4. Contract and semantics decisions

These decisions close open points of contract v1 and are reflected in [06](06-requirements-specification.md) and [07](07-architecture-and-diagrams.md).

| ID | Decision | Alternatives considered | Rationale |
| --- | --- | --- | --- |
| **D-01 Offline timeout** | **15 s** (three 5 s intervals) | 10 s (two intervals, from an earlier draft) | 10 s conflicted with the shared contract and UI materials and risks false OFFLINE on Wi-Fi jitter. Changing it requires a joint change of firmware, backend, frontend and tests. Validated by H-04 / VT-08 |
| **D-02 Device session** | Device sends `session_id` (new at each boot); uniqueness is `(device_id, session_id, seq)` | Unique `(device_id, seq)` only | Resets of `seq` after a reboot would otherwise be rejected as duplicates (FR-13) |
| **D-03 Sensor failure packet** | `water_level_cm` required when `sensor_ok=true`, optional when `false`; such packets are stored as invalid diagnostics | Require a placeholder level | A placeholder could be mistaken for a real reading (FR-02, NFR-09) |
| **D-04 Status payload** | Add `last_valid_at`, `latest_sensor_ok`, `valid_reading_age_sec`; `state` includes `NO_DATA` | Single `last_seen_at` | The UI must separate contact from the last valid measurement (FR-06, FR-09, NFR-09) |
| **D-05 Late packets** | A buffered packet older than the latest accepted `measured_at` is stored but does not change the state | Recompute state from history on every packet | Keeps one event per real transition (FR-05) and keeps the state service simple |
| **D-06 Time** | UTC from NTP; fallback `server_time` from `GET /health`. Before synchronisation the device keeps uptime and converts it later | Server time only | Buffered readings need the time of measurement, not of delivery |
| **D-07 Duplicate** | A repeated `(device_id, session_id, seq)` returns 200, the original `id` and `duplicate: true`; a new record returns 201 | 409 Conflict | The device treats both codes as delivered and removes the packet from its buffer |
| **D-08 NO_DATA** | `state = NO_DATA` when the last valid reading is older than 15 s; `last_known_state` keeps the previous state and the hysteresis continues from it | Keep the old state | An old level must not look current |
| **D-09 Raw value** | Optional `raw_level_cm` next to the filtered `water_level_cm` | Filtered value only | Filters can be compared on original readings (H-03) |
| **D-10 Retries** | Timeout 3 s, pause 1 to 30 s with random jitter; retry on network error, 429, 5xx; skip on 400; stop on 401 and keep the buffer | Fixed pause | Devices do not retry at the same moment; a broken packet does not block the queue |
| **D-11 Buffer** | 720 records, one hour at 5 s; the oldest is dropped and counted | Unlimited | ESP32 memory is limited |
| **D-12 OFFLINE** | Server check once a second; one event per outage and one per return | Compute only on request | The event must exist even if nobody has the page open |
| **D-13 Keys** | `X-API-Key`; device key for measurements only, admin key for thresholds only | One key | The browser never holds the device key |
| **D-14 History** | `from`, `to`, `limit` up to 5000; invalid points are returned with `valid: false` | Hide invalid points | The chart has to show the gap |
| **D-15 Pump** | Simulated only. ON at CRITICAL, OFF at NORMAL, unchanged in WARNING, INHIBITED at NO_DATA or OFFLINE | Physical relay | Shows control logic with an interlock and no actuation risk |
| **D-16 Forecast** | Computed only by the server; without an estimate `eta_to_critical_sec` is `null` and `unavailable_reason` says why | Compute in the browser | One rule, testable without a browser |

### Details fixed while writing the OpenAPI file

| Question left open | Decision | Reason |
| --- | --- | --- |
| What is `recorded_at` | `min(measured_at, received_at)`; the only time used for order, freshness and trend | A clock that runs ahead cannot create a reading in the future |
| Unsynchronised clock | `measured_at` more than 10 s ahead or more than 24 h old gives 400 | 1970 dates would break history |
| Level outside 0 to 400 cm | Stored with `valid: false`, 201 | The fault stays visible; the packet still counts as contact |
| `latest_sensor_ok` | False also for an implausible level | Otherwise a wrong value would look healthy |
| Unknown `device_id` | Registered with thresholds 15 and 20 cm | H3 runs many simulated devices in parallel |
| First reading of a device | Event only if it is WARNING or CRITICAL | Appearing in NORMAL is not a transition |
| Is NO_DATA an event | No | It follows from the age of the last valid reading |
| New thresholds | Applied from the next valid reading | At most one interval later, no artificial events |
| Pump after an interruption in WARNING | The ON or OFF from before it | "Keeps the previous state" of D-15 |
| Forecast conditions | At least 6 valid readings in 60 s, rise of at least 1 cm/min, R² of at least 0.8 | Noise on a flat level must not give a forecast (FR-10) |
| Which readings give the slope | The longest recent part of the window, at least 6 readings, with R² of at least 0.98; if there is none, the whole window | Readings from before the rise would make the forecast too late |
