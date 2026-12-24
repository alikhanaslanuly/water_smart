# 09. Verification and Evaluation Plan

Source: Unified Diploma Project Report, Section 9.

The targets below are **planned acceptance limits**. No hardware calibration or end-to-end timing exists yet. Results marked "simulation" come from the simulator or from the firmware logic on a computer, not from a sensor.

## 1. Metrics and acceptance thresholds

| Metric | Operational definition | Conditions | Target | Status |
| --- | --- | --- | --- | --- |
| Physical level MAE | `Σ │measured − ruler reference│ / 50` | 5 reference heights × 10 readings; fixed vessel and geometry | ≤ 1 cm (provisional) | Not measured |
| End-to-end delay | `t_visible − t_generated` per matched sequence ID | ≥ 20 local runs; clock sync or shared logging boundary | ≤ 5 s; report mean/max | Not measured |
| Delivery ratio (PDR) | `100% × unique stored seq IDs / unique generated seq IDs` | 1-hour run; 2-minute outage and recovery; flush grace period | ≥ 99% after recovery | Pilot, simulation: 100% with the buffer, 75.0% without it, 2-minute outage ([H3](../experiments/h3_delivery/README.md)) |
| Critical detection delay | `t_state_change_event − t_reference_crossing` | Step/ramp series, N = 5 s | ≤ 2 sampling intervals | Not measured |
| API validation correctness | Expected responses / cases | ≥ 20 malformed, unauthorised, sensor-invalid packets | 100% match policy | Passed: 39 cases in `vt03_validation_test.go` |
| Time-to-threshold error | `│ETA − actual remaining│ / actual remaining × 100%` | 3 rising series; invalid/non-rising cases test suppression | ≤ 20% in qualifying cases | Not measured |
| Interface task success | Completed tasks / attempted tasks | 3–5 intended users or representatives; tasks: identify warning, identify offline, find history gap, reject invalid threshold | No numeric claim until study | Not measured |
| Early warning (H2) | Lead time and false alarms on test recordings | 60 s horizon; 8 training and 10 test recordings | Longer lead than the 15 cm threshold without more false alarms | Pilot, simulation: threshold 67.0 s and 20%, linear 69.0 s and 40%, Holt 71.0 s and 40% |
| Next-day archive forecast | MAE 24 hours ahead | Esil at Priishimskoye, 1,382 pairs | Better than "same as today" | 1.37 cm for "same as today", 2.02 cm for the trend ([archive_baseline](../experiments/archive_baseline/README.md)) |

## 2. Test levels

| Level | Inputs and coverage | Evidence retained |
| --- | --- | --- |
| Unit | Threshold boundary and hysteresis; request validators; regression edge cases; median filter; dedup keys | Per-case pass/fail logs, deterministic fixtures |
| Simulator | Normal, rising, rapid rise, drain, noisy, dropout, invalid, sensor-fail sequences with fixed seeds | Scenario config, emitted seq IDs, expected transitions |
| Integration | API + real PostgreSQL: migration, write/read, unique seq, auth, event, status, offline | Test commands, DB snapshot, endpoint responses |
| End-to-end | Device/simulator → API → DB → UI for NORMAL/WARNING/CRITICAL and reconnect | Video/screenshots with matching seq and time |
| Fault injection | 2 min network unplug; retry/replay; `sensor_ok=false`; backend loss and UI retry | Device/buffer logs, stored uniques, stale-state screenshots |
| Load smoke | Bounded rate above the 5 s cadence with measured HTTP/DB errors | Requests/s, error rate, resources, duration |
| Usability / accessibility | Identify warning and offline, find a history gap, reject invalid threshold, keyboard traversal, contrast | Task observations, error counts, viewport screenshots, WCAG checklist |

## 3. Requirement → test IDs

See the traceability table in [06-requirements-specification.md](06-requirements-specification.md#4-traceability-requirement--component--test) (VT-01 … VT-20). Tests added on 24 Dec 2026, not started:

| ID | Procedure | Pass condition |
| --- | --- | --- |
| VT-18 | Import the archive twice, open Live and Archive views, request the status before and after | 1,403 rows, no duplicates, source and unit visible, live state unchanged |
| VT-19 | Give the explanation service a correct text, a text with a changed number and no answer | The changed number and the missing answer both give the template; the AI label is visible |
| VT-20 | Calibrate by section 8, then open the water-quality card | Unit and calibration date are visible; alarms do not change |

## 4. Baseline comparisons

- **Manual observation** (illustrative only): for a simulated inspection interval of 30 or 60 min, delay between a crossing and the next visit can approach that interval. This is a synthetic comparison, **not** a measured operational benefit, until a real inspection interval is documented.
- **Algorithmic baseline:** replay identical rising sequences with trend estimation disabled vs enabled, holding warning/critical rules constant. Report alert lead time, false confidence and forecast suppression. A trend estimate is **advisory** and cannot count as an earlier threshold crossing.

## 5. Reporting and falsification rules

1. Fix vessel dimensions, sensor mounting geometry, environment and intervals **before** any physical test.
2. Keep raw sensor readings next to filtered results; report outliers and missing values instead of deleting them.
3. Use unique sequence numbers in delivery calculations so retries do not inflate success.
4. Use a defensible end-to-end timing method; server `received_at` alone is not one-way sensor-to-server delay.
5. For each scenario and metric record the **expected** result, the **actual** result, sample count, software version, pass/fail and deviations.
6. When hardware is unavailable, report **simulator integration only** — never substitute synthetic levels for physical sensor MAE.

## 6. Hypotheses tested by this plan

H-02 (layout reduces errors), H-03 (MAE ≤ 1 cm), H-04 (15 s timeout), H-05 (linear trend usefulness). See [02-evidence-of-relevance.md](02-evidence-of-relevance.md#4-hypotheses-to-be-validated).

## 7. Coverage of the tests recommended by the experts

**Essential tests before a demonstration (E-03 Q5)**

| Recommended scenario | Where it is covered |
| --- | --- |
| Normal measurements | Simulator "normal" scenario; VT-01 |
| Rising water level | Simulator "rising" and "rapid rise"; VT-05, VT-09 |
| Threshold crossings | VT-05; critical detection delay metric |
| Invalid sensor readings | `sensor_ok=false` in fault injection; VT-03 |
| Wi-Fi disconnection | Fault injection, 2-minute network cut; VT-11 |
| Backend unavailability | Fault injection "backend loss and UI retry"; VT-08 |
| Reconnection | Outage recovery and delivery ratio; VT-11 |
| Expected vs actual results | Reporting rule 5 |
| Missing data must not look like a safe level | VT-07, VT-08 (NFR-09) |

**Conditions for considering a real facility (E-02 Q5)**

| Condition named by the expert | In this project |
| --- | --- |
| Repeatable results for measurement accuracy | MAE test, VT-14 (needs hardware) |
| Correct warning behaviour | VT-05, critical detection delay |
| Reliable handling of communication failures and recovery | VT-11, NFR-03 |
| Sensor and installation assessed for the intended environment | **Out of scope** (laboratory vessel only) |
| Procedures for responding to warnings and maintaining equipment | **Out of scope** |

Out-of-scope items are stated explicitly so that results are not presented as readiness for a real facility.

## 8. Water quality: planned method (next stage)

Source: section 9.5 of the report. **Not implemented and not measured:** no water-quality sensor is selected, wired or calibrated. The section answers the remark of the supervisor with a method and an empty template. Readings would only compare laboratory samples. They do not certify that water is suitable for any use.

| Parameter | Candidate sensor | Unit | Calibration |
| --- | --- | --- | --- |
| pH | Glass electrode with an analogue board | pH | Buffer solutions 7.00 and 4.00 or 10.01; rinse between samples |
| Turbidity | Optical analogue module | NTU after calibration, otherwise volts, "uncalibrated" | Reference standard, for example formazin; affected by light and bubbles |
| TDS | Analogue conductivity module | ppm (mg/L) | Standard solution, temperature compensation; report the conversion factor |
| Water temperature | Waterproof digital probe, DS18B20 type | °C | Comparison with a reference thermometer |
| EC, optional | Conductivity probe | µS/cm | Standard solution; not independent of TDS |

**Integration.** The same path as the level: ESP32, API, a separate table, a card labelled "indicative". The values do not change NORMAL, WARNING or CRITICAL. The contract has to be revised by all three owners first. Analogue outputs may exceed 3.3 V and need a divider. On the ESP32 only ADC1 pins are used, because ADC2 does not work together with Wi-Fi.

**Procedure**

1. At least three samples from documented places, the same container and volume. Record ID, place, date and time.
2. Calibrate before the first sample and check again after the last one.
3. The same depth, stirring and waiting time; rinse the probes between samples. Read pH and EC one after another, they disturb each other.
4. Three readings per parameter. Keep raw values and report outliers.
5. Average the three readings and compare the samples.

| Sample | Place | pH | Turbidity, NTU | TDS, ppm | Temperature, °C | EC, µS/cm |
| --- | --- | --- | --- | --- | --- | --- |
| S-01 | *to be recorded* | – | – | – | – | – |
| S-02 | *to be recorded* | – | – | – | – | – |
| S-03 | *to be recorded* | – | – | – | – | – |

Three readings show repeatability but do not support statistical conclusions. A value is compared with a limit only if the standard for that water use is cited.
