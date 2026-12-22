# H2 Early Warning Pilot Protocol (Fixed Before Evaluation)

Status: **Pilot on simulator data only** (`pilot, simulation`). Full evaluation on physical `data/stand/` recordings and rainstorm scenarios is scheduled before `2027-01-31`.

## Research question (H2 / H-05)

Does short-horizon trend forecasting (OLS linear trend or Holt double exponential smoothing) provide earlier warning before `CRITICAL` (`20.0 cm`) than a `WARNING` threshold (`15.0 cm`) alone, without unacceptable false alarms?

## Fixed parameters and rules (locked prior to running evaluation)

| Parameter / Rule | Fixed Value |
| --- | --- |
| Sampling step (`dt`) | `5 s` (nominal); actual `t_s` timestamps from CSV are used |
| `WARNING` threshold | `15.0 cm` |
| `CRITICAL` threshold | `20.0 cm` |
| Early-warning forecast horizon (`H`) | `60 s` |
| Invalid samples (`sensor_ok = false` or empty level) | Excluded from alarm triggers and model state updates |
| Data split rule | Whole recordings split into disjoint `train` (tuning) and `test` (evaluation) sets; a single recording is never split across train and test |

## Methods compared

1. **Threshold only (`threshold_only`)**: raises an alert on the first valid sample with `level >= 15.0 cm`.
2. **Linear trend (`linear_trend`)**: fits ordinary least-squares slope over the last `W` valid samples (within `W * 10 s` recency window). Raises an alert when `level >= 15.0 cm`, or when `slope >= min_slope` and `level + slope * H >= 20.0 cm` for `confirm_k` consecutive valid samples. `(W, min_slope, confirm_k)` are tuned strictly on `train`.
3. **Holt exponential smoothing (`holt`)**: maintains level `L_t` and trend `b_t` (`cm/s`) over valid samples with smoothing weights `(alpha, beta)`. Raises an alert when `level >= 15.0 cm`, or when `b_t >= min_slope` and `L_t + b_t * H >= 20.0 cm` for `confirm_k` consecutive valid samples. `(alpha, beta, min_slope, confirm_k)` are tuned strictly on `train`.

## Outcome definitions and metrics

- **Positive recording** (`max valid level >= 20.0 cm`, first crossing at `t_crit`):
  - **Hit**: first alert time `t_alert < t_crit`; **Lead time** = `t_crit - t_alert` (seconds).
  - **Miss**: no alert before `t_crit` (`t_alert is None` or `t_alert >= t_crit`).
  - **Miss rate** = `misses / positive_recordings`.
- **Negative recording** (`max valid level < 20.0 cm` throughout):
  - **False alarm**: any alert raised during the recording.
  - **False alarm rate** = `false_alarm_recordings / negative_recordings`.
- **Honest decision rule**: if `threshold_only` matches or outperforms trend/Holt (e.g. lower false alarms with comparable lead time, or zero net gain without extra false alarms), the summary explicitly reports that threshold-only is not worse than trend forecasting.

## Supported CSV schemas

1. **Simulator CSV (`data/sim/*.csv`)**: `t_s, water_level_cm, sensor_ok` (also accepts `level_cm` or `ts_utc`/`t_ms`).
2. **Physical stand CSV (`data/stand/run_XX.csv`)**: `ts_utc, t_ms, raw_distance_cm, raw_level_cm, sensor_ok` (per sprint plan shared stand data schema).
