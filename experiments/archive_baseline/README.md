# Archive baseline: does a simple trend beat "same as today"?

River archive of one post on the Esil River (Priishimskoye), received from Kazhydromet: readings at 08:00 and 20:00, 1 Jan 2025 to 4 Dec 2026. **The source file is not in the repository**, because its terms of use are not confirmed yet (R-16). Only the script and the totals are published.

```bash
python experiments/archive_baseline/archive.py path/to/file.xlsx
cd experiments/archive_baseline && python -m unittest
```

## Method

Forecast of the level 24 hours ahead for every reading that has a full history.

- **Same as today:** the level does not change.
- **Linear trend:** least squares over the last five readings (two days).

Both methods use the same pairs. A gap is skipped, never filled. Nothing is tuned on the data.

## Result

| Period | Pairs | Same as today, MAE | Linear trend, MAE |
| --- | --- | --- | --- |
| All days | 1,382 | **1.37 cm** | 2.02 cm |
| 15 March to 30 April, both years | 188 | **9.11 cm** | 13.21 cm |

The simple trend is worse in both periods. Any later model has to beat "same as today" first. The largest rise is 194 cm in 12 hours on 28 March 2026; its shape is planned as a simulator scenario (PB-09). Full output: [`results/summary.json`](results/summary.json).

## Limits

One post, less than two full years, two flood seasons. The result says nothing about the accuracy of our sensor: the river and the laboratory vessel differ in scale and in measuring interval.
