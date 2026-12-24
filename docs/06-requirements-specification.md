# 06. Requirements Specification

Source: Unified Diploma Project Report, Section 6.

All acceptance conditions below are **evaluation targets**. The state of each check is in [09, section 1](09-verification-and-evaluation-plan.md#1-metrics-and-acceptance-thresholds) and in section 6. FR-16 to FR-18 and NFR-12 were added on 24 Dec 2026 and are not implemented yet.

## 1. Functional requirements (MoSCoW)

| ID | Priority | Requirement | Verifiable acceptance condition |
| --- | --- | --- | --- |
| FR-01 | Must | Generate/send measurement at configurable interval (5 s default). | Ten-minute fixed run: accepted sequence/timestamps within ±20% of N with no injected outage. |
| FR-02 | Must | Authenticate and validate JSON, types, ranges and sensor-health status. | Malformed request → 400; invalid key → 401; well-formed bad sensor sample excluded from alarm/trend. |
| FR-03 | Must | Store device-specific, time-stamped measurement history. | Query by device/period returns correctly ordered unique records. |
| FR-04 | Must | Apply NORMAL, WARNING, CRITICAL thresholds with 1 cm hysteresis. | Scripted rising/falling cases transition on accepted samples per the defined rules. |
| FR-05 | Must | Persist one event per state change; record connectivity changes. | Duplicate POST/retry never causes a duplicate state event. |
| FR-06 | Must | Display latest valid level, state, unit and timestamps (`last_valid_at`, `last_seen_at`). | Screen and API agree; no invalid or missing value is labelled current or zero. |
| FR-07 | Must | Display chronological history with visible missing intervals. | Selected range shows correct points and gaps against controlled API records. |
| FR-08 | Must | Distinguish WARNING and CRITICAL without colour alone. | Text label/icon/banner change with authoritative state. |
| FR-09 | Should | Expose online/offline and last successful contact independently of reading validity. | After >15 s without a received packet show OFFLINE; contact resumes on a new packet. |
| FR-10 | Should | Offer a limited time-to-critical estimate for qualified rising series. | "Unavailable" for too few points, non-rising/unstable, invalid or stale data; error measured on 3 scenarios. |
| FR-11 | Must | Provide simulated pump state with protective conditions (D-15). | ON at CRITICAL, OFF at NORMAL, unchanged in WARNING; INHIBITED at NO_DATA or OFFLINE; no physical control. |
| FR-12 | Must (hardware mode) | Filter repeated sensor observations and report sensor health. | Median of 5 and range rejection assessed with injected spikes and physical reference levels. |
| FR-13 | Must | Buffer and retry failed uploads with session and sequence identification. | Two-minute outage: distinct `(session_id, seq)` pairs reconcile after reconnection without duplicates; a device reboot does not cause valid packets to be rejected. |
| FR-14 | Must | Apply one versioned JSON/UTC API contract. | Device, backend, frontend examples and tests use the same schemas. |
| FR-15 | Must (admin flow) | Reject invalid threshold edits and protect configuration update. | `critical > warning > 0`; failed/unauthorised edit does not change saved values. |
| FR-16 | Should | Import and show the river archive apart from live data (ADR-07). | 1,403 rows imported once with post, unit and source; the screen says "Archive"; the live state does not change. |
| FR-17 | Could | Explain archive statistics and events in plain words (ADR-08). | Every number of the text is present in the supplied facts; if a check fails, a template text is shown. |
| FR-18 | Could | Show indicative water-quality readings ([09, section 8](09-verification-and-evaluation-plan.md#8-water-quality-planned-method-next-stage)). | Shown only after calibration, with unit and calibration date; no effect on alarms. |

## 2. Non-functional requirements

| ID | Priority | Quality target | Acceptance evidence |
| --- | --- | --- | --- |
| NFR-01 | Should | End-to-end update latency | Mean and max over ≥20 local runs; provisional max ≤ 5 s. |
| NFR-02 | Should | Physical level accuracy | MAE ≤ 1 cm provisional, 5 levels × 10 readings; record actual value even if missed. |
| NFR-03 | Must | Communication recovery | 2-minute outage and recovery; unique-measurement delivery ratio ≥ 99% after allowed flushing interval. |
| NFR-04 | Must | Reproducible startup | DB/API start from clean checkout using the documented `docker compose` command. |
| NFR-05 | Must | Credential hygiene | No real key, password or SSID secret committed; placeholder-only examples. |
| NFR-06 | Should | Automated testability | Executable unit cases for validation, hysteresis, outage, trend, API error codes. |
| NFR-07 | Must (UI) | Accessibility | Keyboard paths, visible focus, text labels, WCAG 2.2 AA contrast tests [T12]. |
| NFR-08 | Should | Responsive interface | At 360 px and 1366 px, level/state/freshness and settings stay readable and operable. |
| NFR-09 | Must | Safe unavailability semantics | Offline, invalid sensor sample, no history and backend outage have distinct messages. |
| NFR-10 | Must (prototype env.) | Integrity and local-network safety | Authenticated writes with non-committed key; HTTP + `X-API-Key` confined to a trusted local network. |
| NFR-11 | Should | Traceable development | Each accepted feature traced to DIP task, branch, review and test evidence. |
| NFR-12 | Must for FR-17 | Safe use of a language model | The model has no access to alarm or pump logic; its text is labelled as AI-generated. |

## 3. Canonical state and time semantics

A reading has **three independent meanings**:

1. **Contact** from the device,
2. **Physical validity** of the level,
3. **Water-state classification** derived from a valid observation.

| Parameter | Default |
| --- | --- |
| Measurement interval | 5 s |
| Communication-loss timeout | 15 s |
| State hysteresis | 1 cm |
| WARNING threshold (demo) | 15 cm |
| CRITICAL threshold (demo) | 20 cm |

These thresholds are demonstration settings, **not** site-calibrated emergency limits.

**State rule**

- Valid **rising** reading: WARNING at `level ≥ warning`; CRITICAL at `level ≥ critical`.
- **Falling**: CRITICAL persists until `level < critical − 1 cm`; WARNING persists until `level < warning − 1 cm`.
- Missing or invalid data **cannot** cause an automatic transition to NORMAL.
- When the last valid reading is older than 15 s the state is `NO_DATA`; `last_known_state` keeps the previous state and the hysteresis continues from it (D-08).
- **ONLINE** = the service received any structurally accepted contact packet within 15 s.
- **NO_DATA** = no trustworthy current measurement; **OFFLINE** = connectivity loss. The UI must keep these distinct. (Interviewee E-01 calls the first case "STALE DATA"; in this project it is shown as NO_DATA together with the age of the last valid reading.)

> **Decision D-01:** the offline timeout is **15 s** (three intervals). A 10 s variant from an earlier draft was rejected; changing the value requires a joint change of firmware, backend, frontend and acceptance tests. See [05, §4](05-technology-comparison.md#4-contract-and-semantics-decisions).

## 4. Traceability: requirement → component → test

| Requirement IDs | Architectural responsibility | Verification evidence |
| --- | --- | --- |
| FR-01, FR-12 | Sensor/simulator; firmware | VT-01 cadence; VT-02 physical filtering |
| FR-02, FR-14 | HTTP middleware; validation service | VT-03 API field and auth cases |
| FR-03 | PostgreSQL repository | VT-04 history/ordering integration |
| FR-04, FR-05 | State service; event repository | VT-05 hysteresis and duplicate events |
| FR-06, FR-08 | Dashboard; StatusBadge; TankGauge | VT-06 state/value and non-colour checks |
| FR-07 | HistoryPage; LevelChart; API | VT-07 gap and empty-state checks |
| FR-09, NFR-09 | Freshness service; DevicePage | VT-08 15 s silence, sensor-failure distinction |
| FR-10 | Trend estimator; forecast card | VT-09 prediction and suppression |
| FR-11 | Simulated pump in the state service | VT-10 invalid-data actuation-inhibit |
| FR-13, NFR-03 | Bounded queue; dedup repository | VT-11 outage recovery, PDR, uniqueness |
| FR-15 | Threshold handler; ThresholdForm | VT-12 invalid/save/auth |
| NFR-01 | Simulator + API + dashboard | VT-13 e2e latency |
| NFR-02 | Physical test stand | VT-14 50-reading MAE |
| NFR-04, NFR-05, NFR-10 | Compose; configuration; review | VT-15 clean start, key scan, trusted-network review |
| NFR-06, NFR-11 | Test suites; CI; Git review | VT-16 execution logs, traceability inspection |
| NFR-07, NFR-08 | Shared UI components and pages | VT-17 WCAG checks, responsive viewports |
| FR-16 | Archive import, `archive_levels`, Live / Archive switch | VT-18 import, repeat import, labels, unchanged live state |
| FR-17, NFR-12 | Explanation service behind the API | VT-19 numeric check, template fallback, AI label |
| FR-18 | Water-quality card | VT-20 calibration record and card |

Test definitions: [09-verification-and-evaluation-plan.md](09-verification-and-evaluation-plan.md).

## 5. Stakeholder sources of the requirements

Answers refer to the [interview records](evidence/interview-records-2026-10-21.md).

| Requirement | Source |
| --- | --- |
| FR-06, FR-07 | E-01 Q1, Q2; E-02 Q1 |
| FR-08, NFR-07, NFR-08 | E-01 Q3 |
| FR-09, NFR-09 | E-01 Q4; E-02 Q3; E-03 Q5 |
| FR-10 (Should, not Must) | E-01 Q5; E-03 Q6 |
| FR-11 (simulated only; raised from Could to Must because the project title includes control) | E-02 Q4 |
| FR-12, NFR-02 | E-03 Q3 |
| FR-13, NFR-03 | E-03 Q4 |
| FR-16, FR-17, NFR-12 | Decision of the team after collecting the Kazhydromet data, December 2026 |
| FR-18 | Remark of the supervisor on water quality |
| Test-related requirements (NFR-06, VT-01…VT-17) | E-03 Q5; E-02 Q5 |

Parameters (5 s, 15 s, 1 cm, 15/20 cm, median of 5, MAE ≤ 1 cm) are team decisions, not respondent statements; see the evidence file.

## 6. Status of the requirements, 24 Dec 2026

T: covered by automated tests or a finished check. P: checked only in part or in simulation. N: not started.

| Status | Requirements |
| --- | --- |
| T | FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-08, FR-09, FR-11, FR-14, FR-15, NFR-05, NFR-06, NFR-07, NFR-08, NFR-09, NFR-11 |
| P | FR-01, FR-10, FR-12, FR-13, NFR-03, NFR-04, NFR-10 |
| N | FR-16, FR-17, FR-18, NFR-01, NFR-02, NFR-12 |

## 7. Prioritised product backlog

Ordered by priority: Must items first, Could items are dropped first. Effort and weeks are in [13](13-project-plan.md).

| ID | Item | Requirements | Priority | Owner | Task |
| --- | --- | --- | --- | --- | --- |
| PB-01 | Buy the sensor and ESP32, assemble the stand | FR-12 | Must | A | DIP-32 |
| PB-02 | Run the firmware on the real board, three 2-minute outages | FR-01, FR-13, NFR-03 | Must | A | DIP-20 |
| PB-03 | Calibration (50 readings), 10 filling runs, filter comparison H1 | FR-12, NFR-02 | Must | A | DIP-24 |
| PB-04 | Clean-clone start and check of all five screens on the live API | NFR-04, FR-06 to FR-09 | Must | B | DIP-26 |
| PB-05 | Measure end-to-end delay, at least 20 runs | NFR-01 | Must | B | DIP-28 |
| PB-06 | Full delivery experiment H3, 10 repeats per condition | FR-13, NFR-03 | Must | B | DIP-25 |
| PB-07 | Final report, slides, demo video and rehearsals | All | Must | A, B, N | DIP-22 |
| PB-08 | Archive import, API endpoint and Live / Archive switch | FR-16 | Should | B, N | not started |
| PB-09 | Early-warning experiment H2 on stand data and the March 2026 flood shape | FR-10 | Should | N | DIP-33 |
| PB-10 | Usability sessions with 5–8 people and an operator interview | NFR-07, NFR-08 | Should | N | DIP-27, DIP-29 |
| PB-11 | Explanation of archive data by a language model | FR-17, NFR-12 | Could | B, N | not started |
| PB-12 | Indicative water-quality card (temperature, TDS) | FR-18 | Could | A | not started |

A: Alikhan, B: Bekarys, N: Nursultan. "Not started" means that the card is created when the work starts.
