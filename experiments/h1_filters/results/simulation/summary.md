# H1 (committee): filters of the level sensor (simulation)

**Generated data, not measurements.** It shows only that the calculation works. It says nothing about the accuracy of the real sensor: that is **not measured**.

Reference height 35 cm. Calibration readings: 50 of 50, without any echo: 0.

## Calm water at known heights

| Filter | Readings | MAE, cm | RMSE, cm | Largest error, cm | Mean signed error, cm |
| --- | ---: | ---: | ---: | ---: | ---: |
| raw | 50 | 0.26 | 0.70 | 4.69 | -0.10 |
| median of 5 | 50 | 0.10 | 0.12 | 0.34 | -0.03 |
| moving average of 5 | 50 | 0.13 | 0.25 | 1.01 | -0.04 |
| Kalman | 50 | 0.18 | 0.32 | 1.15 | -0.06 |

![Errors by filter](errors.svg)

## Rising water

Kalman was tuned on sim_04, sim_10, sim_03, sim_06, sim_09 (q = 1e-06, r = 0.1). All filters were compared on sim_07, sim_01, sim_05, sim_02, sim_08.

| Filter | MAE, cm | RMSE, cm | Largest error, cm | Lag behind raw, s (sim_08, 20.9 cm/min) |
| --- | ---: | ---: | ---: | ---: |
| raw | 0.31 | 0.81 | 5.45 | 0.0 |
| median of 5 | 0.13 | 0.16 | 0.80 | 0.8 |
| moving average of 5 | 0.21 | 0.38 | 2.17 | 0.9 |
| Kalman | 0.11 | 0.14 | 0.57 | 0.4 |

![Fastest evaluation run](fastest-run.svg)
