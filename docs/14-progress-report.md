# 14. Progress Report

State of the project on 25 Dec 2026, end of week 4. The plan is in [13](13-project-plan.md), links to every task are in [11](11-evidence-log.md). All results are **simulation**: the physical sensor is not connected yet.

## 1. What works

The full software chain works: simulated device, Go API, PostgreSQL, React dashboard. It starts with one command.

| Requirements ([06](06-requirements-specification.md)) | Total | Tested | Partly or in simulation | Not started |
| --- | ---: | ---: | --- | --- |
| Functional, Must | 13 | 10 | FR-01, FR-12, FR-13 | – |
| Functional, Should and Could | 5 | 1 | FR-10 | FR-16, FR-17, FR-18 |
| Non-functional | 12 | 6 | NFR-03, NFR-04, NFR-10 | NFR-01, NFR-02, NFR-12 |
| **All** | **30** | **17 (57%)** | **7** | **6** |

## 2. Core scenario, run on 25 Dec 2026

Clean clone in a separate Linux environment, `docker compose up --build`, then `docker compose --profile simulator run --rm simulator demo`. The same check on the team laptop is still open (PB-04).

| Step | What happens | Result |
| --- | --- | --- |
| 1 | Normal level, about 11 cm | NORMAL, pump OFF |
| 2 | Water rises above 15 cm | WARNING at 15.02 cm, one event |
| 3 | Water keeps rising | Forecast "1 min" to the critical level, reached after 50 s |
| 4 | Water reaches 20 cm | CRITICAL at 20.05 cm, one event, simulated pump ON |
| 5 | Wi-Fi is off for 45 s | OFFLINE after 15 s, the old level is marked "not current", pump INHIBITED |
| 6 | Wi-Fi is back | ONLINE, all buffered readings delivered |
| 7 | Sensor disconnected, board online | Device Online, level NO_DATA after 15 s, pump INHIBITED |

63 of 63 readings were stored, each one once: 54 valid and 9 invalid, because the sensor was disconnected in step 7.

## 3. Tests

210 tests, 210 passed on 25 Dec 2026: 121 interface, 23 Go with PostgreSQL, 22 firmware logic, 44 Python. The commands are in the README of each folder. CI runs them for every pull request.

## 4. Schedule and cost

**Against the plan in [13](13-project-plan.md), weeks 1–4:** 9 results planned, 9 done (data files, sensor list, contract, API, database, simulator, firmware logic, CI, design documents). SV = 0. That plan was written in week 4, so for these weeks it mostly records finished work.

**Against the sprint plan** the check is stricter. The baseline is the plan of 22 Dec: 20 cards with a due date. A card counts only when it is Done on the board. Merged code without the required measurement counts as zero.

![Sprint burndown](assets/burndown-sprint-dec.png)

| Card | Due | Owner | On the board |
| --- | --- | --- | --- |
| DIP-31, DIP-17, DIP-18, DIP-38 | 23 Dec | A, B, B, N | Done |
| DIP-16, DIP-21, DIP-34, DIP-35 | 24 Dec | B, B, B, N | Done |
| DIP-20 Firmware on the board | 24 Dec | A | Open: waits for the board |
| DIP-26 Interface on the live API | 24 Dec | N, B | Open: clean start and five screens |
| DIP-23, DIP-33, DIP-37 | 25 Dec | B, N, N | Done |
| DIP-32, DIP-24 Stand and calibration | 25 Dec | A | Open: wait for the sensor |
| DIP-28 Delay measurement | 25 Dec | B | Open: tests merged, VT-13 not measured |
| DIP-25 Experiment H3 | 25 Dec | B | Open: pilot done, 10 repeats left |
| DIP-29 Operator interview | 25 Dec | N | Open: materials ready |
| DIP-39 Slides | 26 Dec | N | Done one day early |
| DIP-30 Evidence log | 26 Dec | A | In progress |

| Measure | Value |
| --- | --- |
| Planned value, PV | 18 cards |
| Earned value, EV | 12 cards |
| Schedule variance, SV = EV − PV | **−6 cards** |
| Schedule index, SPI = EV / PV | **0.67** |
| Cost: PV, EV, AC | 0 ₸ each, the parts are planned for week 5 |
| Cost variance, CV = EV − AC | **0 ₸** |
| Budget | 34,224 ₸ planned, 44,254 ₸ limit, unchanged |

**Velocity**, cards with work finished per week: 0, 1, 0, 13. Average 3.5. Nine more cards were closed in week 4, but their work was finished in October, so they are not counted.

**Effort of the finished work.** There is no time log. The hours below were estimated afterwards with the three-point method of [13, section 1](13-project-plan.md#1-effort-estimate). They are not measured, so no labour cost variance is calculated. October is the work for Pre-Defense 1, the rest was done in December.

| Finished work | Owner | Evidence | O / M / P | E |
| --- | --- | --- | --- | ---: |
| October: literature, context diagram, verification plan, risks, repository | A | #2, #4, #5, #7 | 18 / 26 / 40 | 27.0 |
| October: decisions, requirements, component diagram, task board | B | #10–#13 | 16 / 24 / 36 | 24.7 |
| October: proposal, three interviews, system comparison, use cases, UX, first React version, report | N | #1, #3, #6, #8, #9 | 28 / 40 / 60 | 41.3 |
| Search for Kazhydromet data | N | SDS-37 | 4 / 6 / 10 | 6.3 |
| Sensor comparison, wiring, divider | A | #31 | 6 / 9 / 14 | 9.3 |
| API contract and simulator | B | #24 | 10 / 14 / 22 | 14.7 |
| Database, REST API, forecast, simulated pump | B | #25, #26 | 17 / 24 / 39 | 25.3 |
| Tests of validation, history, states and outage | B | #27, #28 | 8 / 12 / 18 | 12.3 |
| Docker Compose | B | #29 | 3 / 4 / 8 | 4.5 |
| Experiment H3, pilot | B | #30 | 8 / 11 / 18 | 11.7 |
| Five views on the live API | N | #14, #17, #18 | 14 / 20 / 30 | 20.7 |
| 360 px layout, accessibility, CI | N | #19, #20 | 6 / 9 / 15 | 9.5 |
| Experiment H2, pilot | N | #21 | 8 / 11 / 18 | 11.7 |
| Usability and interview materials, slides | N | #15, #16, #22, #23 | 11 / 16 / 25 | 16.7 |
| ESP32 firmware with buffer and its tests | A | #32 | 12 / 18 / 28 | 18.7 |
| Stand forms, logger, H1 scripts | A | #33, #34 | 8 / 12 / 18 | 12.3 |
| Evidence log, plan, water-quality method, shared updates | A | #35–#42 | 10 / 14 / 22 | 14.7 |
| **Total:** A 82, B 93, N 106 | | | | **281** |

**Forecast.** About 281 hours are finished and 169 remain, so about 62% of the estimated effort is done. 216 hours are available in weeks 5–10. With SPI 0.67 the need would be about 254 hours, without the Could items about 209. PB-11 and PB-12 are dropped first if the work falls behind again.

![Remaining work](assets/burndown-remaining.png)

## 5. Revised scope

| Item | Before | Now | Reason |
| --- | --- | --- | --- |
| Sensor of the first stand | A02YYUW | JSN-SR04T, A02YYUW optional | Not in local shops, long delivery |
| Stand recordings and calibration | Week 4 | Weeks 5–8 | No sensor yet |
| H1, H2, H3 in full | H1 in week 4; H2, H3 later | All by week 9 | H1 depends on the stand |
| Kazhydromet archive (FR-16) | Not in scope | Should, weeks 6–8 | Real data for one river post |
| Model explanation (FR-17), water quality (FR-18) | Not in scope | Could, dropped first | Not needed for the core |

## 6. Risks

Status on 25 Dec 2026. Numbers and responses are in [13, section 4](13-project-plan.md#4-risks-in-numbers).

| ID | Status |
| --- | --- |
| R-01 | **Open, the highest.** Order the sensor and the board from local stock in week 5 |
| R-02, R-03 | Open until the stand is assembled; the divider is calculated |
| R-04 | 100% delivery in simulation; the probability stays the same until the check on the board |
| R-05, R-07, R-08 | Controlled by contract tests, separate forecast label and secret scan |
| R-09 | Open: invitations go out in week 5 |
| R-14 | Higher attention: sprint SPI is 0.67, review every week |
| R-15, R-16 | Open: 0 ₸ spent; archive files are outside the repository |
| R-17 | Not active until PB-11 starts |
| R-18 | New: the live demonstration fails |
