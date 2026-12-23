# Recordings of the stand (DIP-32)

Status on 24 Dec 2026: **no recordings yet, the sensor is not bought.** Simulated recordings are in `iot/simulator/data/` and must not be copied here.

| File | Columns |
| --- | --- |
| `run_01.csv`, `run_02.csv` ... | `ts_utc, t_ms, raw_distance_cm, raw_level_cm, sensor_ok`: every ping, not filtered |
| `runs.csv` | `run_id, date, fill_rate_l_min, start_cm, end_cm, sensor, ref_height_cm, air_temp_c, notes` |
| `marks.csv` | `run_id, mark_cm, t_ms`: when the water reached a mark of the ruler, taken from the video |

Files with measurements are never edited. If a run is bad, write `exclude: reason` in its `notes`: H1 skips it and names it in the report.

## How to record a run

Preparation: [docs/12-hardware.md](../../docs/12-hardware.md), sections 2 to 4.

```bash
cd iot/firmware
pio run -e stand_logger_uart -t upload          # or stand_logger_trig_echo; close the monitor afterwards
pip install pyserial
python tools/stand_logger.py --port COM5 fill --run-id run_01 --ref-height 35.2
```

1. Fill the vessel to about 5 cm and wait until the water is calm.
2. Start the video. The ruler **and the screen with the running time** must be visible.
3. Press Enter and open the water. Do not pour under the sensor. Stop at about 22 cm, then press Ctrl+C.
4. From the video write into `marks.csv` when the water passed each whole centimetre. `t_ms` is the time on the screen × 1000. At least 5 marks per run, with a stop also its beginning and end.
5. Add the row to `runs.csv`.

| Runs | How | Time from 5 to 22 cm |
| --- | --- | --- |
| `run_01` to `run_07` | Steady | 3 to 5 min |
| `run_08`, `run_09` | Fast | about 1 min |
| `run_10` | Steady with a stop of about 40 s in the middle | 3 to 5 min |
| `run_11` to `run_14`, for H2 | Steady or fast, **stop at 13 to 18 cm** and record one more minute | — |

Flow for the wanted time, in L/min: `area of the vessel in cm² × 17 / 1000 / minutes`. For a round vessel 40 cm wide and 4 minutes it is 5.3 L/min.

## Who uses the data

- H1, filters: `python experiments/h1_filters/analyze.py --ref-height 35.2`
- H2, early warning: `python experiments/h2_early_warning/run_pilot.py --input-dir data/stand`. The script turns the pings into readings every 5 s. Without runs that stop below 20 cm it cannot give a false alarm rate. The first half of the runs is used for tuning and the second for the comparison, so for H2 record slow, fast and short runs in mixed order.
