# 08. UX and Prototype

Source: Unified Diploma Project Report, Section 8 (updated for Live Pre-Defense sprint, December 2026).

## 1. Prototype status

| Item | State |
| --- | --- |
| Implementation | Five React + TypeScript views in a single-page application (`frontend/`), Vite `6.4.6` (bound to `localhost` by default) |
| Visual system | Dual-theme Studio Bento UI (Architectural Light + Telemetry Dark), tabular monospace metrics, WCAG 2.2 AA verified (`52` contrast checks + `16` axe checks) |
| Vessel & thresholds | Aligned to the **25 cm** laboratory vessel with **15 cm** `WARNING` and **20 cm** `CRITICAL` defaults (`DIP-38`) |
| Data & failure honesty | Live API v1.1 polling every **2 s** (`GET /api/v1/status`, `/measurements`, `/events`, `/devices`, `PUT /thresholds`). Demo mode is strictly opt-in (`VITE_DEMO_MODE=true`); when the backend fails or is unconfigured, the UI shows `SERVER DATA UNAVAILABLE` and keeps the last valid reading with its timestamp instead of falling back to demo data (`DIP-38`, `DIP-26`) |
| Backend link | Checked against `frontend/scripts/mock-api.mjs` (full contract v1.1 + D-08/D-15/D-16); live integration against Bekarys's Go API is scheduled as soon as `DIP-18` is merged |
| Simulated pump & forecast | Dashboard displays `Pump Control` with explicit `Simulation` badge (`ON` / `OFF` / `INHIBITED` + reason, D-15) and server-provided `trend.unavailable_reason` (D-16); browser-side ETA calculation is removed |
| Mobile (`360 px`) | Level, state banner, freshness (`Last Valid Reading`), device status, and mode badge (`Demo / Mock Data` / `Live`) are visible at `360 × 780` without scrolling (`DIP-35`); PWA is out of sprint scope |

**To run in live API mode:**
```bash
cd frontend
cp .env.example .env   # set VITE_API_BASE_URL=http://localhost:8080
npm ci && npm run dev
```

**To run in explicit demo mode (no backend):**
```bash
cd frontend
VITE_DEMO_MODE=true npm run dev   # http://localhost:5173
```

---

## 2. Scenarios and screens (updated screenshots, 15/20 cm · 25 cm vessel)

### UC-01 — Dashboard, TankGauge & Simulated Pump

The operator sees the current water level (`16.4 cm`), warning banner, `Last Valid Reading` age separately from `Last contact`, calibrated `0–25 cm` `TankGauge`, visible chart gaps for missing/invalid samples, backend forecast status, and `Pump Control (Simulation)`.

![UC-01 Dashboard (Light, 1366 px): warning banner, 16.4 cm hero card, 15/20 cm thresholds, 0–25 cm chart and TankGauge](assets/ui-01-dashboard.png)

![UC-01 Dashboard (Dark, 1366 px): Telemetry Dark theme with WCAG 2.2 AA contrast](assets/ui-06-dashboard-dark.png)

### UC-02 — History and trend context

The operator selects device and timeframe (`2h` / `6h` / `12h`), inspects chronological readings on a `0–25 cm` scale with explicit line breaks (`connectNulls={false}`) on missing intervals and `sensor_ok=false` points, and exports CSV.

![UC-02 History (1366 px): device and status filters, 0–25 cm chart with visible line breaks, measurements table](assets/ui-02-history.png)

### UC-03 — Events and warnings

The operator distinguishes threshold transitions, connectivity drops, device health faults, and simulated pump transitions with severity badges, Active Alerts, and Event Type Breakdown meters.

![UC-03 Events (1366 px): severity/type filters, event log, active alerts and breakdown](assets/ui-03-events.png)

### UC-04 — Device status

The operator checks `Last Contact` separately from `Last Valid Reading` and `Sensor Health`. Unprovided API metrics (`Delivery Ratio`, `Firmware Version`, delivery rate series) honestly display `No data` rather than hardcoded placeholders.

![UC-04 Device status (1366 px): honest No data indicators and separate contact vs valid timestamps](assets/ui-04-device-status.png)

### UC-05 — Threshold settings

An authorised administrator edits `WARNING` (`15 cm`) and `CRITICAL` (`20 cm`) thresholds with an in-memory `X-API-Key` (never written to `localStorage`). Invalid (`critical <= warning`) or rejected updates leave saved values unchanged; live `0–25 cm` preview reflects changes before saving.

![UC-05 Threshold settings (1366 px): 15/20 cm defaults, validation hints and 0–25 cm zone preview](assets/ui-05-threshold-settings.png)

### Mobile viewport (`360 × 780`, DIP-35)

At `360 px`, the mode badge (`Demo / Mock Data`), state banner, current water level, freshness (`Last Valid Reading`), and device status all fit above the fold with zero horizontal overflow and visible keyboard focus outlines.

![Mobile 360 px view: mode badge, warning banner, water level, freshness and bottom dock](assets/ui-07-mobile-360.png)

---

## 3. Failure-state reference designs

Earlier monochrome failure-state concepts retained as fixtures alongside live VT-08 automated tests:

![Failure state: offline device with labelled historical value](assets/failure-01-offline.png)

![Failure state: rejected threshold edit](assets/failure-02-invalid-threshold.png)

---

## 4. Scenario → requirement mapping

| Scenario | Requirements |
| --- | --- |
| UC-01 | FR-06, FR-08, FR-10, FR-11 (simulated pump), NFR-07, NFR-09 |
| UC-02 | FR-07, NFR-08 |
| UC-03 | FR-05, FR-08 |
| UC-04 | FR-09, NFR-09 (`last_valid_at` separate from `last_seen_at`, [07](07-architecture-and-diagrams.md#7-rest-api-contract-v11)) |
| UC-05 | FR-15, NFR-10 |

## 5. Verification status

- **Automated frontend suite (`cd frontend && npm test`):** `8` test files, `121` tests passing (`contract`, `freshness`, `contrast` 52 WCAG 2.2 AA pairs, `a11y` 16 axe checks, `baseline`, `dip38`, `dip26`, `dip35`).
- **VT-17 (`360 px` and `1366 px`):** verified in browser with screenshots saved in [`docs/usability/screenshots/`](usability/screenshots/) and summary in [`docs/usability/vt17-mobile-360-report.md`](usability/vt17-mobile-360-report.md).
- **Usability study (`H-02`, 5–8 participants) & operator interview (`DIP-29`):** instruments and outreach kit ready ([11](11-usability-study.md), [`docs/usability/operator-interview-kit.md`](usability/operator-interview-kit.md)); sessions scheduled after `2027-01-05` (`not yet conducted`).
- **Presentation artefacts (`DIP-39`):** 11-slide deck outline in [`08-slides.md`](08-slides.md) and 7-minute speaker script in [`08-speaker-notes.md`](08-speaker-notes.md).
