# Smart Drainage System — Frontend

A React + TypeScript dashboard rebuilt to match the UI mockups in the Pre-defense report (Figures 2–6):
Dashboard, History, Events, Device Status, and Threshold Settings.

## Run locally

Requires Node.js 18+.

```bash
npm install
npm run dev
```

Open the local URL printed by Vite (normally `http://localhost:5173`).

## Production build

```bash
npm run build
npm run preview
```

## Project structure

```text
frontend/
├── src/
│   ├── components/    # StatusBadge, TankGauge, LevelChart
│   ├── pages/         # Dashboard, History, Events, DeviceStatus (+ ThresholdSettings)
│   ├── services/      # api.ts (HTTP REST integration, runtime response validation)
│   ├── __tests__/     # contract and freshness unit tests
│   └── types/         # telemetry.ts (TypeScript definitions)
├── package.json
└── tsconfig.json
```

Supporting files that Vite/React need but that are not part of the layers above: `index.html`, `vite.config.ts`, `tsconfig.app.json`, `tsconfig.node.json`, and in `src/`: `main.tsx` (entry), `App.tsx` (shell, navigation), `useLiveData.ts` (polling), `status.ts` (freshness classification), `data.ts` (demo data generator), `format.ts` (date/number helpers), `ui.tsx` (shared cards, KPI tiles, selects, pager), `styles.css`.

`TankGauge` is a ready-to-use SVG gauge that is not mounted on any screen, so the UI stays identical to the report figures.

## Current behaviour

- With `VITE_API_BASE_URL` empty the application runs in **Demo / Mock Data** mode. Demo readings are never presented as live sensor data.
- With `VITE_API_BASE_URL` set, every screen reads from the Go API (contract v1.1) and **demo data is never used**. If the backend fails, the UI says so and keeps only the last received values, labelled as not current.
- Dashboard and Device Status show `last_valid_at` (last valid reading, with its age) separately from `last_seen_at` (last contact). The level is labelled "Current" only when the device is online, the latest sensor reading is valid and the last valid reading is not older than 15 s; otherwise it is labelled "Last Valid" and a banner names the cause.
- Distinct banners: `CONNECTING`, `SERVER DATA UNAVAILABLE` (backend unreachable, HTTP error, timeout or malformed response), `DEVICE OFFLINE`, `SENSOR FAULT`, `NO DATA` (contract state `NO_DATA`, or valid reading older than 15 s). A missing level is shown as "—", never 0.
- Status, history and events responses are validated at runtime; any violation of the contract is treated as a failed request.
- Time-to-critical is shown only when the server provides it and the reading is current.
- History filters, event filters/search, CSV export, refresh and threshold validation are interactive.
- Threshold Settings in live mode sends `PUT /api/v1/thresholds` with an admin key typed into the form (kept in memory only, sent as `X-API-Key`). The saved values change only after the server confirms; offline timeout and trend estimation are controlled by the server and read-only.
- Delivery ratio, update delay, firmware version and last sequence are not in the API contract and show "—" in live mode.
- Screens are keyboard-operable (skip link, labelled controls, sortable table headers with `aria-sort`, alert/status roles on the state banner).

## Backend integration

Copy `.env.example` to `.env` and set `VITE_API_BASE_URL` to the backend origin, for example `http://localhost:8080`. Configure `VITE_DEVICE_ID` if the device ID differs. The backend must allow the dev origin through CORS.

| Call | Frequency |
| --- | --- |
| `GET /api/v1/status?device_id=...` | every 5 s |
| `GET /api/v1/measurements?device_id=...&limit=1000` | every 15 s |
| `GET /api/v1/events?device_id=...&limit=200` | every 15 s |
| `PUT /api/v1/thresholds` | on save |

Status response (all fields except `trend` are required; `level_cm`, `last_valid_at`, `valid_reading_age_sec` and `last_seen_at` may be `null`, `state` may be `NO_DATA`):

```json
{
  "device_id": "esp32-001",
  "state": "NORMAL",
  "level_cm": 12.4,
  "last_valid_at": "2026-10-22T10:00:00Z",
  "valid_reading_age_sec": 1,
  "latest_sensor_ok": true,
  "online": true,
  "last_seen_at": "2026-10-22T10:00:01Z",
  "thresholds": { "warning_cm": 15, "critical_cm": 20 },
  "trend": { "rate_cm_per_min": 0.0, "eta_to_critical_sec": null }
}
```

Shapes the contract document leaves open, assumed by the UI and to be confirmed with the backend (DIP-18):

- History items: `{ "id", "level_cm"?, "valid", "recorded_at", "seq"? }`; the UI sorts them by time and derives the state from the current thresholds, without hysteresis. The range selector filters the fetched window (latest 1000 records).
- Events: `{ "items": [{ "id", "type", "occurred_at", "level_cm"?, "device_id"? }] }` with `type` one of `STATE_NORMAL`, `STATE_WARNING`, `STATE_CRITICAL`, `ONLINE`, `OFFLINE`, `SENSOR_FAULT`, `SENSOR_RECOVERED`; other types are shown as System events.
- Threshold update: `PUT /api/v1/thresholds` with `{ "device_id", "warning_cm", "critical_cm" }`; `400` returns `{ "error": { "message" } }`, `401` means a wrong key.

## Tests and local mock server

```bash
npm test
npm run mock-api
```

`npm test` runs the contract-validation and freshness-classification unit tests (supporting VT-06 and VT-08), the WCAG contrast test and jsdom axe-core checks of every page and banner state (supporting VT-17), and the baseline-variant test. `npm run mock-api` starts a stand-in API on port 8080 for trying live mode before the Go service exists; switch its behaviour with `curl -X POST localhost:8080/__scenario/<name>` where `<name>` is `normal`, `rising`, `sensor_fault`, `offline`, `no_data`, `server_error` or `malformed`. The admin key defaults to `change-me-admin-key`.

Opening the app with `?variant=baseline` shows only the level and the chart, with no state banner, freshness information or navigation. It is the comparison view for the usability study (H-02, see `docs/11-usability-study.md`).

Do not treat successful UI rendering as proof of backend or sensor integration.
