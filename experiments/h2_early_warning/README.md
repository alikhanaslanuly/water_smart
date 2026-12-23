# H2 Early Warning Pilot (`experiments/h2_early_warning/`)

Compares three early-warning methods for the 25 cm laboratory drainage vessel (`WARNING = 15 cm`, `CRITICAL = 20 cm`, horizon `H = 60 s`):

1. `threshold_only` — alert when valid level reaches `15 cm`.
2. `linear_trend` — OLS slope over trailing valid samples.
3. `holt` — Holt double exponential smoothing.

Fixed protocol and definitions: [PROTOCOL.md](PROTOCOL.md).

## Run in one command (Python 3 standard library only)

```bash
python experiments/h2_early_warning/run_pilot.py
```

This generates reproducible simulator CSVs (`data/sim/train/`, `data/sim/test/`), tunes parameters strictly on whole `train` recordings, evaluates on disjoint whole `test` recordings, and writes:
- `results/pilot-summary.md` & `results/pilot-summary.json`
- `results/pilot-comparison.svg` & `results/pilot-trajectory-example.svg` (labelled **pilot, simulation**)

## Run on physical stand recordings (`data/stand/`)

```bash
python experiments/h2_early_warning/run_pilot.py --input-dir data/stand
```

The stand saves a raw ping every 0.4 s. They are turned into readings every 5 s with the median of the last 5 pings, as in the firmware. Runs with `exclude` in the notes of `runs.csv` are skipped. Results go to `results/stand/`, the simulation pilot is not overwritten. A false alarm rate needs runs that stop below 20 cm.

## Run unit tests

```bash
python -m unittest discover -s experiments/h2_early_warning
```
