# Smart Drainage System — Pre-Defense Slides (11 Slides, DIP-39)

Team: **Astana IT University, School of Software Engineering, SE-2409**  
Members: **Amanzholov Alikhan** (IoT & Hardware) · **Kenzhebek Bekarys** (Backend & Architecture) · **Mukhidinov Nursultan** (Frontend, UX & H2)  
Supervisor: **Shyryn Tutkyshbayeva**

*Data discipline: every number below comes strictly from verified test and experiment files in the repository. Unmeasured metrics are explicitly marked "not measured". Simulator outputs are explicitly labelled "pilot, simulation".*

---

## Slide 1 — Title & Problem
**Title:** Smart Drainage System: Honest IoT Water-Level Monitoring  
**Subtitle:** Laboratory prototype for water-level monitoring and telemetry trustworthiness (AITU, SE-2409)

- **Problem:** Periodic manual inspections catch rising water late, while typical dashboards keep displaying a stale "safe" number during Wi-Fi outages or sensor failures as if the level were still current.
- **Users:** Drainage duty operator (live monitoring and incident response) and administrator (threshold configuration).
- **Goal:** An end-to-end chain `ESP32 / simulator -> Go API -> PostgreSQL -> React UI` that explicitly separates **device connectivity**, **sensor validity**, and **reading freshness**.

---

## Slide 2 — Solution & Core Engineering Rules
**Title:** Three Independent Signals Instead of "One Number on a Screen"

- **Separate timestamps (D-04, D-08):** `last_seen_at` (last contact with the controller) is shown separately from `last_valid_at` (last valid sensor measurement).
- **Explicit failure semantics (VT-08):**
  - `> 15 s` without contact -> `DEVICE OFFLINE` (last level clearly labelled as historical).
  - Controller online, `sensor_ok=false` -> `SENSOR FAULT` / `NO DATA` (never resets an active alert to `NORMAL`).
  - API unreachable -> `SERVER DATA UNAVAILABLE` (no silent fallback to demo data).
- **Safe control layer (D-15):** **Simulated pump control only** (`ON` at `CRITICAL`, `OFF` at `NORMAL`, hold previous state at `WARNING`, **`INHIBITED`** on `NO_DATA` or `OFFLINE`). Physical pump actuation is out of scope.

---

## Slide 3 — Architecture & REST API Contract v1.1
**Title:** Unified REST API v1.1 Contract (`D-06…D-16`)  
*Visual:* `docs/assets/component.png`

- **Device / simulator:** Samples every `5 s` with `session_id + seq` (uniqueness on `(device_id, session_id, seq)` — D-02, D-07), `720`-record local buffer (1 hour, D-11), exponential retry backoff `1–30 s` (D-10).
- **Backend (Go + PostgreSQL):** Validation, deduplication, single source of truth for alert states with `1 cm` hysteresis (`15 / 20 cm` thresholds), `1 s` background `OFFLINE` checker (D-12), server-side trend forecast (D-16), and simulated pump state (D-15).
- **Frontend (React + TypeScript):** Polls `/api/v1/status` every `2 s`, validates JSON contract at runtime, performs zero browser-side alarm or ETA math; admin `X-API-Key` is kept strictly in tab memory (D-13).

---

## Slide 4 — Before (Pre-Defense 1) vs After (Sprint Dec 22–26)
**Title:** From a Static 60/75 cm Mockup to a Verified Engineering Interface  
*Visual:* `ui-01-dashboard.png` (Light), `ui-06-dashboard-dark.png` (Dark), and `ui-07-mobile-360.png` (Mobile `360 px`)

| Area | Before (Pre-Defense 1) | After (Sprint Dec 22–26) |
| --- | --- | --- |
| Thresholds & scale | `60 / 75 cm`, axis `0–100 cm` | `15 / 20 cm`, laboratory vessel scale `0–25 cm` |
| Missing/invalid chart points | Continuous interpolated line | Visible line gaps (`null` breaks + `connectNulls={false}`) |
| Server failure | Silent demo fallback + "Online" | `SERVER DATA UNAVAILABLE` + last valid reading & timestamp; demo requires `VITE_DEMO_MODE=true` |
| Device metrics | Hardcoded `99.6%`, `2.8 s`, `v1.0.3`, `Healthy` | Live API values or honest `No data` |
| Polling & forecast | `5 s` + browser linear regression | `2 s` + server-only forecast (`unavailable_reason`) |
| Security & quality | Vite `6.4.5`, `host: 0.0.0.0`, 0 tests | Vite `6.4.6`, no `0.0.0.0`, **121 automated tests** + GitHub Actions CI |
| Mobile view | Mode badge hidden on narrow screens | `360 px`: level, state, freshness, and mode badge visible without scrolling |

---

## Slide 5 — Live Demo (7-Step End-to-End Walkthrough)
**Title:** End-to-End Verification Scenario

1. Single-command startup -> water level in `NORMAL` range, `last_valid_at` shown live.
2. Water rises -> transitions `WARNING (15 cm)` -> `CRITICAL (20 cm)`, exactly one event per state change.
3. Below critical -> displays server-computed ETA to `CRITICAL` (or explicit `unavailable_reason`).
4. At `CRITICAL` -> `Pump Control (Simulation)` transitions to `ON`.
5. Disconnect Wi-Fi -> after `15 s`, UI switches to `DEVICE OFFLINE`, marks previous reading historical, and sets pump to `INHIBITED`.
6. Restore Wi-Fi -> buffered readings flush cleanly, filling the chart gap with zero duplicates.
7. Disconnect sensor while controller stays online -> device stays `Online`, state becomes `NO DATA` / `SENSOR FAULT`.

*Backup plan:* The same 7 steps on the reproducible simulator plus a pre-recorded backup video; a dedicated portable Wi-Fi router is brought to the defense.

---

## Slide 6 — Sensor Selection, 25 cm Test Stand & Wiring
**Title:** Hardware Layer (Alikhan)

- **Sensor candidates:**
  - `A02YYUW` — `3 cm` blind zone, `3.3–5 V` supply, UART interface, `35 cm` mounting height (best for the compact `25 cm` vessel, planned upgrade: not in local stock).
  - `JSN-SR04T V3.0` — `23 cm` blind zone, requires voltage divider on `ECHO` for ESP32 `3.3 V` logic, `55 cm` mounting height (**chosen for the first stand**, in local stock).
  - `A01NYUB` — `28 cm` blind zone, suited for deeper vessels.
- **Level formula (ADR-06):** `level = calibrated_ref_height - air_gap_distance`.
- **Shared stand CSV format:** `data/stand/run_01.csv` (`ts_utc, t_ms, raw_distance_cm, raw_level_cm, sensor_ok`).
- **Physical calibration & MAE status:** *not measured* (owned by Alikhan in `docs/12-hardware.md` and `experiments/h1_filters/` as hardware assembly completes).

---

## Slide 7 — Experimental Results: H1, H2 Pilot & H3 Pilot
**Title:** Experimental Evidence (Strictly Verified Repository Numbers)  
*Visual:* `experiments/h2_early_warning/results/pilot-comparison.svg`

- **H1 (Sensor filtering, Alikhan):** Stand MAE and filter latency — **not measured**, the sensor is not available yet. Logger, forms and the comparison of four filters are ready (`experiments/h1_filters/`); acceptance target `MAE <= 1 cm`.
- **H2 (Early warning, Nursultan — *pilot, simulation*, `experiments/h2_early_warning/results/pilot-summary.md`):**
  - Disjoint whole-recording split (`8 train` / `10 test`, horizon `H = 60 s`, thresholds `15 / 20 cm`):
    - `threshold_only (15 cm)`: mean lead **67.0 s** (median **70.0 s**), false alarm rate **20.0% (1/5)**, miss rate **0.0% (0/5)**.
    - `linear_trend (OLS)`: mean lead **69.0 s** (median **70.0 s**), false alarm rate **40.0% (2/5)**, miss rate **0.0% (0/5)**.
    - `holt`: mean lead **71.0 s** (median **70.0 s**), false alarm rate **40.0% (2/5)**, miss rate **0.0% (0/5)**.
  - **Honest finding:** On the simulation pilot, threshold-only (`15 cm`) is **not worse** than linear trend or Holt (+2–4 s lead time does not justify doubling false alarms). Full evaluation on `data/stand/` is scheduled before `2027-01-31`.
- **H3 (Delivery during loss and outages, Bekarys — *pilot, simulation*, `experiments/h3_delivery/results/pilot/summary.md`):**
  - 3 runs per condition, 288 readings each:

    | Condition | With buffer | Without buffer | Duplicates in DB |
    | --- | ---: | ---: | ---: |
    | Loss 30% | **100.0%** | 86.8% | 0 |
    | Outage 2 min | **100.0%**, recovery up to 23.8 s | 75.0% | 0 |
  - The same check of the firmware logic on a computer: 3 outages of 2 minutes, 103 of 103 readings stored once (`iot/firmware/host/results/outage-120s.json`, *simulation*). A real ESP32: **not measured**. Full H3 by `2027-01-31`.

---

## Slide 8 — Addressing Committee & Supervisor Feedback
**Title:** Traceability From Pre-Defense 1 Remarks to Repository Artifacts

| Remark | Sprint Status | Artifact / Evidence |
| --- | --- | --- |
| UI ran on mock data only | Five views on API v1.1; Go API, PostgreSQL and interface start with one command | `docker-compose.yml`, `frontend/src/services/api.ts`, `backend/` |
| Mobile usability (`360 px`) | Completed in responsive web UI (PWA out of scope) | `docs/usability/vt17-mobile-360-report.md`, `screenshots/mobile-360-dashboard.png` |
| Missing control in "monitoring and control" | Simulated pump control (`ON/OFF/INHIBITED`, D-15) | `Dashboard.tsx` (`Pump Control · Simulation`), `backend/internal/domain/` |
| H2 (early warning) | Simulation pilot completed; supports `data/stand/` CSVs | `experiments/h2_early_warning/results/pilot-summary.md` |
| Interviews & usability study | Protocol, SUS, `?variant=baseline`, outreach kit & 8 questions ready; interview after Jan 5 | `docs/11-usability-study.md`, `docs/usability/operator-interview-kit.md` |
| CI & PR evidence | GitHub Actions CI workflow ready; evidence log tracked | `.github/workflows/ci.yml`, `docs/11-evidence-log.md` |
| Water quality (pH/TDS/turbidity) | Methodology and recording template documented (`§9.5`), next phase | `docs/09` section 8, PDF §9.5 (*not measured*) |
| Sensor model and `3.3 V` schematic | Three models compared; `JSN-SR04T` for the first stand, `A02YYUW` as an upgrade; drawings and divider calculated, bench measurement *not done* | `docs/12-hardware.md` |
| ESP32 firmware with buffer | Compiles, logic tested on a computer; real board *not measured* | `iot/firmware/` |
| Public YouTrack | Opens without signing in | `https://siitwura.youtrack.cloud/` |
| H1 calibration, H3 delivery | H1: scripts ready, *not measured*. H3: pilot, simulation | `experiments/h1_filters/`, `experiments/h3_delivery/` |

---

## Slide 9 — Scope Boundaries & Honest Limitations
**Title:** What This Prototype Does NOT Claim

- **Laboratory `25 cm` test vessel**, not an operational municipal drainage collector (no testing for silt buildup, icing, battery autonomy, or corrosive environments).
- **No physical pump actuation:** Only safe backend pump simulation with `INHIBITED` interlock on invalid or stale data.
- **Local Wi-Fi + HTTP + `X-API-Key`:** Appropriate for a controlled laboratory demo (NFR-10); internet deployment would require TLS and full user authentication.
- **Experimental maturity:** H2 and H3 are *pilot, simulation* only; the firmware on a real ESP32, H1, end-to-end latency VT-13, and operator usability sessions (SUS, 5–8 participants) are still **not measured**.

---

## Slide 10 — Individual Team Contributions
**Title:** Responsibility Split (SE-2409)

- **Amanzholov Alikhan (IoT & Hardware):** Sensor trade-off and `3.3 V`-safe schematic (`DIP-31`), ESP32 firmware with `720`-record buffer (`DIP-20`), `data/stand/` test vessel (`DIP-32`), H1 filter experiment (`DIP-24`), and evidence log `docs/11-evidence-log.md` (`DIP-30`).
- **Kenzhebek Bekarys (Backend & Architecture):** OpenAPI contract `api/openapi.yaml` (`DIP-16a`), PostgreSQL migrations (`DIP-17`), Go REST API (`DIP-18`), reproducible simulator (`DIP-16b`), Docker Compose (`DIP-21`), backend pump simulation (`DIP-34`), API and state tests (`DIP-23`, `DIP-28`), and the H3 pilot (`DIP-25`).
- **Mukhidinov Nursultan (Frontend, UX, CI & H2):** UI fixes & Vite `6.4.6` (`DIP-38`), 5 views on API v1.1 + simulated pump (`DIP-26`), Studio Bento dual-theme redesign + `360 px` mobile layout & WCAG 2.2 AA (`DIP-35`, 121 tests), GitHub Actions CI (`DIP-37`), Python H2 early-warning pilot (`DIP-33`), operator interview & confirmation kit (`DIP-29`), and pre-defense slides & `docs/08` (`DIP-39`).

---

## Slide 11 — Roadmap to Final Defense (January – February 2027)
**Title:** Milestones After Pre-Defense

| Target Date | Milestone | Owner | Completion Criterion |
| --- | --- | --- | --- |
| `2027-01-15` | Firmware & physical stand verification + H1 (50 calibration points) | Alikhan | `data/stand/` CSVs + measured MAE (target `<= 1 cm`) |
| `2027-01-31` | Full H2 evaluation (physical stand + rainstorm runs) | Nursultan | Re-run `run_pilot.py --input-dir data/stand` under locked protocol |
| `2027-01-31` | Full H3 evaluation (`>= 10` repeats per loss/outage profile) | Bekarys | PDR table (target `>= 99%`), 0 duplicates |
| `2027-02-10` | Full E2E test suite and VT-13 end-to-end latency measurement | Bekarys | `t_visible - t_generated`, target `<= 5 s` |
| `2027-02-25` | 5–8 usability sessions (SUS + `baseline` vs `full`) + operator interview + E-01…E-03 confirmations | Nursultan | `tools/usability/analyze.py` report + `docs/evidence/confirmations/` |
| *Optional* | Water temperature & TDS (`§9.5`) | Alikhan | Only after sensor calibration |
