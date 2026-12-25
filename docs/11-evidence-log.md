# 11. Evidence Log (DIP-30)

One row per task of the sprint 22 to 26 December 2026: card, pull request, commit, evidence, status. It answers the committee remark that individual contributions must be traceable by direct links. Checked against the repository (`main` at `011759c`) and the public YouTrack on 24 Dec 2026, rows of pull requests #41 to #44 on 25 Dec 2026.

**Rules.** A missing link is written as "none" and is never invented. A result obtained without hardware is marked "simulation". "Not measured" stays until the raw data is in the repository. The person who merges a pull request adds its number and commit here.

## 1. Tasks


### Alikhan

| Task | YouTrack | Pull request | Commit | Evidence | Status |
| --- | --- | --- | --- | --- | --- |
| DIP-31 Sensor and wiring | [SDS-38](https://siitwura.youtrack.cloud/issue/SDS-38) | [#31](https://github.com/alikhanaslanuly/water_smart/pull/31) | [`254dbe6`](https://github.com/alikhanaslanuly/water_smart/commit/254dbe6) | [12-hardware.md](12-hardware.md), [drawing](assets/wiring-uart.png) | Merged; bench measurement **not measured** |
| DIP-20 Firmware | [SDS-26](https://siitwura.youtrack.cloud/issue/SDS-26) | [#32](https://github.com/alikhanaslanuly/water_smart/pull/32) | [`e852fc9`](https://github.com/alikhanaslanuly/water_smart/commit/e852fc9) | [iot/firmware](../iot/firmware/README.md), [delivery check](../iot/firmware/host/results/outage-120s.json) (simulation) | Merged; real board **not measured** |
| DIP-32 Stand recordings | [SDS-44](https://siitwura.youtrack.cloud/issue/SDS-44) | [#33](https://github.com/alikhanaslanuly/water_smart/pull/33) | [`15dca7f`](https://github.com/alikhanaslanuly/water_smart/commit/15dca7f) | [data/stand](../data/stand/README.md) | Merged; scripts and forms ready; recordings **not measured** |
| DIP-24 Calibration and H1 | [SDS-30](https://siitwura.youtrack.cloud/issue/SDS-30) | [#34](https://github.com/alikhanaslanuly/water_smart/pull/34) | [`f4c9e5a`](https://github.com/alikhanaslanuly/water_smart/commit/f4c9e5a) | [h1_filters](../experiments/h1_filters/README.md) | Merged; scripts ready; 50 readings and MAE **not measured** |
| DIP-30 This log | [SDS-36](https://siitwura.youtrack.cloud/issue/SDS-36) | [#39](https://github.com/alikhanaslanuly/water_smart/pull/39) | [`24c66f3`](https://github.com/alikhanaslanuly/water_smart/commit/24c66f3) | this page, [video plan](evidence/demo-video-plan.md) | In progress |

### Bekarys

| Task | YouTrack | Pull request | Commit | Evidence | Status |
| --- | --- | --- | --- | --- | --- |
| DIP-16 Contract and simulator | [SDS-22](https://siitwura.youtrack.cloud/issue/SDS-22) | [#24](https://github.com/alikhanaslanuly/water_smart/pull/24) | [`0888677`](https://github.com/alikhanaslanuly/water_smart/commit/0888677), [`1e0300e`](https://github.com/alikhanaslanuly/water_smart/commit/1e0300e) | [openapi.yaml](../api/openapi.yaml), [simulator](../iot/simulator/README.md) | Merged |
| DIP-17 Database | [SDS-23](https://siitwura.youtrack.cloud/issue/SDS-23) | [#25](https://github.com/alikhanaslanuly/water_smart/pull/25) | [`1d53973`](https://github.com/alikhanaslanuly/water_smart/commit/1d53973) | [migrations](../backend/migrations/00001_create_schema.sql) | Merged |
| DIP-18 REST API, with the simulated pump (DIP-34) | [SDS-24](https://siitwura.youtrack.cloud/issue/SDS-24) | [#26](https://github.com/alikhanaslanuly/water_smart/pull/26) | [`0538403`](https://github.com/alikhanaslanuly/water_smart/commit/0538403) | [backend](../backend/README.md) | Merged; card of DIP-34: [SDS-45](https://siitwura.youtrack.cloud/issue/SDS-45) |
| DIP-23 Validation tests | [SDS-29](https://siitwura.youtrack.cloud/issue/SDS-29) | [#27](https://github.com/alikhanaslanuly/water_smart/pull/27) | [`5d0d279`](https://github.com/alikhanaslanuly/water_smart/commit/5d0d279) | [VT-03](../backend/internal/httpapi/vt03_validation_test.go), [VT-04](../backend/internal/httpapi/vt04_history_test.go) | Merged |
| DIP-28 State and event tests | [SDS-34](https://siitwura.youtrack.cloud/issue/SDS-34) | [#28](https://github.com/alikhanaslanuly/water_smart/pull/28) | [`b12741e`](https://github.com/alikhanaslanuly/water_smart/commit/b12741e) | [VT-05](../backend/internal/httpapi/vt05_state_test.go) | Merged; VT-13 not measured |
| DIP-21 Docker Compose | [SDS-27](https://siitwura.youtrack.cloud/issue/SDS-27) | [#29](https://github.com/alikhanaslanuly/water_smart/pull/29) | [`4f714eb`](https://github.com/alikhanaslanuly/water_smart/commit/4f714eb) | [docker-compose.yml](../docker-compose.yml) | Merged |
| DIP-25 H3 pilot | [SDS-31](https://siitwura.youtrack.cloud/issue/SDS-31) | [#30](https://github.com/alikhanaslanuly/water_smart/pull/30) | [`7790f34`](https://github.com/alikhanaslanuly/water_smart/commit/7790f34) | [pilot summary](../experiments/h3_delivery/results/pilot/summary.md) (simulation) | Merged; full H3 by 31 Jan 2027 |

### Nursultan

| Task | YouTrack | Pull request | Commit | Evidence | Status |
| --- | --- | --- | --- | --- | --- |
| DIP-38 Interface fixes | [SDS-42](https://siitwura.youtrack.cloud/issue/SDS-42) | [#17](https://github.com/alikhanaslanuly/water_smart/pull/17) | [`fc24f82`](https://github.com/alikhanaslanuly/water_smart/commit/fc24f82) | [tests](../frontend/src/__tests__/dip38.test.ts) | Merged |
| DIP-26 Interface on the API | [SDS-32](https://siitwura.youtrack.cloud/issue/SDS-32) | [#14](https://github.com/alikhanaslanuly/water_smart/pull/14), [#18](https://github.com/alikhanaslanuly/water_smart/pull/18) | [`aab4610`](https://github.com/alikhanaslanuly/water_smart/commit/aab4610), [`bb6ecb0`](https://github.com/alikhanaslanuly/water_smart/commit/bb6ecb0) | [api.ts](../frontend/src/services/api.ts), [tests](../frontend/src/__tests__/dip26.test.tsx) | Merged |
| DIP-35 Screen of 360 px | [SDS-40](https://siitwura.youtrack.cloud/issue/SDS-40) | [#19](https://github.com/alikhanaslanuly/water_smart/pull/19) | [`c01b424`](https://github.com/alikhanaslanuly/water_smart/commit/c01b424) | [report](usability/vt17-mobile-360-report.md) | Merged |
| DIP-37 CI | [SDS-41](https://siitwura.youtrack.cloud/issue/SDS-41) | [#20](https://github.com/alikhanaslanuly/water_smart/pull/20) | [`5a2c267`](https://github.com/alikhanaslanuly/water_smart/commit/5a2c267) | [ci.yml](../.github/workflows/ci.yml) | Merged |
| DIP-33 H2 pilot | [SDS-39](https://siitwura.youtrack.cloud/issue/SDS-39) | [#21](https://github.com/alikhanaslanuly/water_smart/pull/21) | [`bae102a`](https://github.com/alikhanaslanuly/water_smart/commit/bae102a) | [pilot summary](../experiments/h2_early_warning/results/pilot-summary.md) (simulation) | Merged; full H2 by 31 Jan 2027 |
| DIP-27 Usability plan | [SDS-33](https://siitwura.youtrack.cloud/issue/SDS-33) | [#15](https://github.com/alikhanaslanuly/water_smart/pull/15) | [`f8dec40`](https://github.com/alikhanaslanuly/water_smart/commit/f8dec40) | [11-usability-study.md](11-usability-study.md) | Plan merged; sessions not held |
| DIP-29 Operator interview | [SDS-35](https://siitwura.youtrack.cloud/issue/SDS-35) | [#16](https://github.com/alikhanaslanuly/water_smart/pull/16), [#22](https://github.com/alikhanaslanuly/water_smart/pull/22) | [`03a5f17`](https://github.com/alikhanaslanuly/water_smart/commit/03a5f17), [`d253ce1`](https://github.com/alikhanaslanuly/water_smart/commit/d253ce1) | [12-operator-interview…](12-operator-interview-and-evidence-audit.md), [kit](usability/operator-interview-kit.md) | Materials merged; interview not held |
| DIP-39 Slides | [SDS-43](https://siitwura.youtrack.cloud/issue/SDS-43) | [#23](https://github.com/alikhanaslanuly/water_smart/pull/23) | [`faa1445`](https://github.com/alikhanaslanuly/water_smart/commit/faa1445) | [08-slides.md](08-slides.md) | Merged |

### Shared follow-up changes

The team combines its parts, so these changes touch files of several owners. The author is visible in the commit.

| Task | YouTrack | Pull request | Commit | Evidence | Status |
| --- | --- | --- | --- | --- | --- |
| DIP-33 Early warning reads stand recordings | [SDS-39](https://siitwura.youtrack.cloud/issue/SDS-39) | [#35](https://github.com/alikhanaslanuly/water_smart/pull/35) | [`f7f211f`](https://github.com/alikhanaslanuly/water_smart/commit/f7f211f) | [tests](../experiments/h2_early_warning/test_h2.py) | Merged |
| DIP-37 CI also checks firmware and Python | [SDS-41](https://siitwura.youtrack.cloud/issue/SDS-41) | [#36](https://github.com/alikhanaslanuly/water_smart/pull/36) | [`66cb7e1`](https://github.com/alikhanaslanuly/water_smart/commit/66cb7e1) | [ci.yml](../.github/workflows/ci.yml) | Merged |
| DIP-13 Method for water quality | [SDS-19](https://siitwura.youtrack.cloud/issue/SDS-19) | [#37](https://github.com/alikhanaslanuly/water_smart/pull/37) | [`50964d9`](https://github.com/alikhanaslanuly/water_smart/commit/50964d9) | [09, section 8](09-verification-and-evaluation-plan.md#8-water-quality-planned-method-next-stage) | Merged |
| DIP-39 Slides with H3 and hardware status | [SDS-43](https://siitwura.youtrack.cloud/issue/SDS-43) | [#38](https://github.com/alikhanaslanuly/water_smart/pull/38) | [`ca1e566`](https://github.com/alikhanaslanuly/water_smart/commit/ca1e566) | [08-slides.md](08-slides.md) | Merged |
| DIP-30 Requirements, architecture, plan and prices updated | [SDS-36](https://siitwura.youtrack.cloud/issue/SDS-36) | [#41](https://github.com/alikhanaslanuly/water_smart/pull/41), [#42](https://github.com/alikhanaslanuly/water_smart/pull/42) | [`250745a`](https://github.com/alikhanaslanuly/water_smart/commit/250745a), [`f3309a4`](https://github.com/alikhanaslanuly/water_smart/commit/f3309a4) | [13-project-plan.md](13-project-plan.md) | Merged |
| DIP-30 AI usage log | [SDS-36](https://siitwura.youtrack.cloud/issue/SDS-36) | [#43](https://github.com/alikhanaslanuly/water_smart/pull/43), [#44](https://github.com/alikhanaslanuly/water_smart/pull/44) | [`dff2039`](https://github.com/alikhanaslanuly/water_smart/commit/dff2039), [`99ce088`](https://github.com/alikhanaslanuly/water_smart/commit/99ce088) | [ai_usage_log.md](ai_usage_log.md) | Merged |

Tasks of Pre-Defense 1 (October 2026) are pull requests [#1 to #13](https://github.com/alikhanaslanuly/water_smart/pulls?q=is%3Apr+is%3Amerged) and the plan in [10](10-project-management-and-risks.md#3-evidence-of-progressive-contributions).

## 2. Remarks of the committee

| Remark | Done | Open |
| --- | --- | --- |
| Backend, database and connection to the interface exist only as a design | PR [#18](https://github.com/alikhanaslanuly/water_smart/pull/18), [#25](https://github.com/alikhanaslanuly/water_smart/pull/25), [#26](https://github.com/alikhanaslanuly/water_smart/pull/26), [#29](https://github.com/alikhanaslanuly/water_smart/pull/29) | Rehearsal of the whole demo |
| Exact sensor model is not chosen | Three models compared; JSN-SR04T for the first stand, A02YYUW as an upgrade: [12](12-hardware.md#1-choice-of-the-sensor) | Purchase |
| Voltage levels for 3.3 V logic, physical schematic | [Drawings and divider calculation](12-hardware.md#3-wiring) | [Measurement on the bench](12-hardware.md#4-check-before-the-sensor-is-connected-to-the-esp32) |
| Links to YouTrack, commits and pull requests | This page | New rows after each merge |
| Stand, 10 or more recordings, by 20 Dec 2026 | Logger, forms and procedure | Recordings: **not measured**, deadline passed, waiting for the sensor |
| Calibration 5 × 10 and four filters, by 20 Dec 2026 | Scripts checked on generated data | MAE: **not measured**, deadline passed, waiting for the sensor |
| ESP32 firmware with a buffer, by 15 Jan 2027 | [Firmware](../iot/firmware/README.md), logic checked against the real API | Three outages on the real board |
| H2, by 31 Jan 2027 | Pilot, simulation: PR [#21](https://github.com/alikhanaslanuly/water_smart/pull/21) | Data of the stand |
| H3, by 31 Jan 2027 | Pilot, simulation: PR [#30](https://github.com/alikhanaslanuly/water_smart/pull/30) | All conditions, 10 repeats |
| Usability (SUS, 5 to 8 people) and operator interview, by 25 Feb 2027 | Plan and materials: PR [#15](https://github.com/alikhanaslanuly/water_smart/pull/15), [#16](https://github.com/alikhanaslanuly/water_smart/pull/16), [#22](https://github.com/alikhanaslanuly/water_smart/pull/22) | Sessions and interview |

## 3. Remarks of the supervisor

| Remark | Done | Open |
| --- | --- | --- |
| YouTrack must be public | Cards open without signing in, checked on 24 Dec 2026 | None |
| Circuit diagram | [12, section 3](12-hardware.md#3-wiring) | Photo of the assembled circuit |
| Water quality | Method and empty template: [09, section 8](09-verification-and-evaluation-plan.md#8-water-quality-planned-method-next-stage) | Sensors are the next stage, *not measured* |
| Mobile support | Interface at 360 px: PR [#19](https://github.com/alikhanaslanuly/water_smart/pull/19) | None in this version |
| Fill in and send the link | none | Which link and where to: ask the supervisor |

## 4. Submitted versions

| Version | Date | Tag |
| --- | --- | --- |
| Pre-Defense 1 | 24 Oct 2026 | [`pre-defense-1`](https://github.com/alikhanaslanuly/water_smart/tree/pre-defense-1) |
| Probation period 1 | 24 Oct 2026 | [`prob-period-1`](https://github.com/alikhanaslanuly/water_smart/tree/prob-period-1) |
| Prototype for the live pre-defense | planned 26 Dec 2026 | none |
