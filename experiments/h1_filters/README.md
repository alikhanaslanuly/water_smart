# H1 (committee): which filter reduces the error without hiding a fast rise? (DIP-24)

Status on 24 Dec 2026: **not measured, the sensor is not bought.** The scripts are ready and were checked on generated data. [`results/simulation`](results/simulation/summary.md) shows only that the calculation works and **must not be quoted as accuracy of the sensor**.

Compared on the same raw pings: raw signal, median of 5 (used in the firmware), moving average of 5, Kalman filter with level and rate as the state.

## Measure

Prepare the stand by [docs/12-hardware.md](../../docs/12-hardware.md), upload the stand logger, then:

```bash
python iot/firmware/tools/stand_logger.py --port COM5 calibrate
```

The script asks for 5, 10, 15, 20 and 25 cm while filling, then 25 to 5 cm while draining, 5 readings each time: 50 readings of 15 pings. It can be interrupted and continued. All raw pings are saved in `data/calibration_raw.csv`. Set the level again by the ruler for every reading and read the ruler at eye height.

Write down for the report: date, sensor, reference height, width of the vessel, air temperature.

The behaviour on rising water is taken from the runs in [`data/stand`](../../data/stand/README.md).

## Calculate

```bash
python experiments/h1_filters/analyze.py --ref-height 35.2   # measurements -> results/stand/
python experiments/h1_filters/analyze.py --simulate          # generated data -> results/simulation/
cd experiments/h1_filters && python -m unittest              # tests
```

The result is `summary.md` with tables, `summary.json` and two charts.

## Rules fixed before the measurement

- Error: output after the last ping of the series minus the ruler level. MAE, RMSE, largest and mean signed error.
- Target: MAE of at most 1 cm for the median of 5 (NFR-02). The real value is published even if it is worse.
- The reference height is measured before the calibration and is not fitted to its results.
- Kalman is tuned only on filling runs, never on the calibration. Runs are sorted by speed and divided in turn: one half for tuning, the other for the comparison of all filters.
- On rising water the reference is a straight line between neighbouring ruler marks.
- Lag: median of (raw − filter) divided by the rate, on the fastest comparison run.

## Limits

- The ruler is read with an error of about 1 mm on calm water and more on rising water.
- The logger pings every 0.4 s, so a window of 5 is 2 s long. The firmware takes its 5 pings in a shorter burst every 5 s, so its lag is smaller than the lag shown here.
- One sensor, one vessel, clean water.
