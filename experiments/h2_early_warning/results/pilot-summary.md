# H2 Early Warning Evaluation Summary (pilot, simulation)

- **Data source:** `pilot, simulation` (train recordings: `8`, held-out test recordings: `10`; whole-recording split, zero overlap).
- **Fixed rules:** `WARNING = 15 cm`, `CRITICAL = 20 cm`, forecast horizon `H = 60 s`.

| Method | Tuned Parameters (on train only) | Positive / Negative Test Runs | Mean Lead Time (s) | Median Lead Time (s) | False Alarm Rate | Miss Rate |
| --- | --- | --- | --- | --- | --- | --- |
| `threshold_only` | `fixed 15 cm` | 5 / 5 | 67.0 | 70.0 | 20.0% (1/5) | 0.0% (0/5) |
| `linear_trend` | `window=6, min_slope=0.03, confirm_k=2` | 5 / 5 | 69.0 | 70.0 | 40.0% (2/5) | 0.0% (0/5) |
| `holt` | `alpha=0.3, beta=0.4, min_slope=0.03, confirm_k=2` | 5 / 5 | 71.0 | 70.0 | 40.0% (2/5) | 0.0% (0/5) |

**Honest finding (pilot, simulation):** Threshold-only (`WARNING = 15 cm`) is not worse than the trend methods on the held-out test recordings (threshold lead time 67.0 s, FAR 20.0% vs holt lead time 71.0 s, FAR 40.0%).

![H2 comparison chart (pilot, simulation)](pilot-comparison.svg)

![H2 example trajectory (pilot, simulation)](pilot-trajectory-example.svg)
