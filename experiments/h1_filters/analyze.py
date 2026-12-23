#!/usr/bin/env python3
"""H1: which filter reduces the error without hiding a fast rise? Python 3.9+, no packages.

python experiments/h1_filters/analyze.py --ref-height 35.2      measurements of the stand
python experiments/h1_filters/analyze.py --simulate             check of the method on generated data
"""

import argparse
import csv
import json
import statistics
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from charts import bars_svg, run_svg
from filters import Ping, errors, make_filters, kalman, tuning_grid
from simulate import simulate

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TARGET_MAE_CM = 1.0
EXPECTED_READINGS = 50

Mark = Tuple[float, float]  # t_s, level_cm


@dataclass
class Point:
    """One calibration reading: a series of pings at a known height."""
    direction: str
    height_cm: float
    repeat: int
    pings: List[Ping]


@dataclass
class Run:
    """One filling run with ruler marks taken from the video."""
    run_id: str
    pings: List[Ping]
    marks: List[Mark]

    @property
    def rate(self) -> float:
        """Mean rate between the first and the last mark, cm/s."""
        return (self.marks[-1][1] - self.marks[0][1]) / (self.marks[-1][0] - self.marks[0][0])

    def reference(self, t: float) -> Optional[float]:
        """Ruler level at the time t: a straight line between neighbouring marks."""
        for (t0, y0), (t1, y1) in zip(self.marks, self.marks[1:]):
            if t0 <= t <= t1:
                return y0 + (y1 - y0) * (t - t0) / (t1 - t0)
        return None


def read_csv(path: Path) -> List[dict]:
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def load_calibration(path: Path, ref_height_cm: float) -> List[Point]:
    groups: Dict[tuple, List[Ping]] = defaultdict(list)
    for r in read_csv(path):
        level = ref_height_cm - float(r["raw_distance_cm"]) if r["sensor_ok"] == "true" else None
        groups[(r["direction"], float(r["height_cm"]), int(r["repeat"]))].append((float(r["t_ms"]) / 1000, level))
    return [Point(*key, pings) for key, pings in groups.items()]


def load_runs(stand_dir: Path) -> Tuple[List[Run], List[str]]:
    """Runs with at least two marks. A run with 'exclude' in its notes is skipped and reported."""
    marks: Dict[str, List[Mark]] = defaultdict(list)
    for r in read_csv(stand_dir / "marks.csv"):
        marks[r["run_id"]].append((float(r["t_ms"]) / 1000, float(r["mark_cm"])))
    notes = {r["run_id"]: r["notes"] or "" for r in read_csv(stand_dir / "runs.csv")}
    runs, skipped = [], []
    for path in sorted(stand_dir.glob("run_*.csv")):
        run_id = path.stem
        if "exclude" in notes.get(run_id, "").lower():
            skipped.append(f"{run_id}: {notes[run_id]}")
        elif len(marks[run_id]) < 2:
            skipped.append(f"{run_id}: fewer than two marks in marks.csv")
        else:
            pings = [(float(r["t_ms"]) / 1000, float(r["raw_level_cm"]) if r["sensor_ok"] == "true" else None)
                     for r in read_csv(path)]
            runs.append(Run(run_id, pings, sorted(marks[run_id])))
    return runs, skipped


def split_runs(runs: Sequence[Run]) -> Tuple[List[Run], List[Run]]:
    """Whole runs, ordered by speed and taken in turn, so slow and fast ones are in both parts."""
    ordered = sorted(runs, key=lambda r: r.rate)
    return ordered[::2], ordered[1::2]


def run_pairs(run: Run, output: Sequence[Optional[float]]) -> List[Tuple[float, float]]:
    pairs = []
    for (t, _), value in zip(run.pings, output):
        reference = run.reference(t)
        if value is not None and reference is not None:
            pairs.append((value, reference))
    return pairs


def tune_kalman(runs: Sequence[Run]) -> Tuple[float, float]:
    """Smallest RMSE on the tuning runs. Calibration readings are never used here."""
    return min(tuning_grid(), key=lambda qr: errors(
        [pair for run in runs for pair in run_pairs(run, kalman(run.pings, *qr))])["rmse"])


def lag_behind_raw(run: Run, output: Sequence[Optional[float]]) -> float:
    """How many seconds the filter is behind the raw signal while the level rises.

    The difference between them divided by the rate. The median is used because spikes of the
    raw signal are not a delay. A constant error of the sensor cancels out.
    """
    diff = [z - y for (t, z), y in zip(run.pings, output)
            if z is not None and y is not None and run.reference(t) is not None]
    return statistics.median(diff) / run.rate


def analyze(points: Sequence[Point], runs: Sequence[Run]) -> dict:
    if len(runs) >= 2:
        tuning, evaluation = split_runs(runs)
        q, r = tune_kalman(tuning)
    else:
        tuning, evaluation, q, r = [], [], None, None
    filters = make_filters(q, r) if q is not None else make_filters(0, 0)
    if q is None:
        filters.pop("Kalman")  # nothing to tune it on
    result = {"kalman": {"q": q, "r": r}, "tuning_runs": [x.run_id for x in tuning],
              "evaluation_runs": [x.run_id for x in evaluation], "calibration": {}, "filling": {}}
    for name, apply in filters.items():
        pairs = []
        for p in points:
            last = apply(p.pings)[-1]
            if last is not None:
                pairs.append((last, p.height_cm))
        if pairs:
            result["calibration"][name] = errors(pairs)
        if evaluation:
            fastest = max(evaluation, key=lambda x: x.rate)
            result["fastest_run"] = {"run_id": fastest.run_id, "rate_cm_per_min": fastest.rate * 60}
            result["filling"][name] = {
                **errors([pair for run in evaluation for pair in run_pairs(run, apply(run.pings))]),
                "lag_fastest_s": lag_behind_raw(fastest, apply(fastest.pings)),
            }
    result["readings"] = len(points)
    result["readings_without_echo"] = len(points) - result["calibration"].get("raw", {"n": 0})["n"]
    return result


def report(result: dict, source: str, ref_height_cm: float, skipped: Sequence[str]) -> str:
    lines = [f"# H1 (committee): filters of the level sensor ({source})", ""]
    if source == "simulation":
        lines += ["**Generated data, not measurements.** It shows only that the calculation works. "
                  "It says nothing about the accuracy of the real sensor: that is **not measured**.", ""]
    lines += [f"Reference height {ref_height_cm:g} cm. Calibration readings: {result['readings']} of {EXPECTED_READINGS}"
              f", without any echo: {result['readings_without_echo']}.", ""]
    if result["calibration"]:
        lines += ["## Calm water at known heights", "",
                  "| Filter | Readings | MAE, cm | RMSE, cm | Largest error, cm | Mean signed error, cm |",
                  "| --- | ---: | ---: | ---: | ---: | ---: |"]
        lines += [f"| {n} | {e['n']} | {e['mae']:.2f} | {e['rmse']:.2f} | {e['max']:.2f} | {e['bias']:+.2f} |"
                  for n, e in result["calibration"].items()]
        if source != "simulation":
            mae = result["calibration"]["median of 5"]["mae"]
            verdict = "reached" if mae <= TARGET_MAE_CM else "NOT reached"
            complete = "" if result["readings"] >= EXPECTED_READINGS else " on an incomplete set"
            lines += ["", f"Target MAE of at most {TARGET_MAE_CM:g} cm for the firmware filter (median of 5): "
                          f"**{verdict}{complete}**, {mae:.2f} cm."]
        lines += ["", "![Errors by filter](errors.svg)", ""]
    if result["filling"]:
        fastest = result["fastest_run"]
        lines += ["## Rising water", "",
                  f"Kalman was tuned on {', '.join(result['tuning_runs'])} (q = {result['kalman']['q']:g}, "
                  f"r = {result['kalman']['r']:.3g}). All filters were compared on {', '.join(result['evaluation_runs'])}.", "",
                  f"| Filter | MAE, cm | RMSE, cm | Largest error, cm | Lag behind raw, s ({fastest['run_id']}, "
                  f"{fastest['rate_cm_per_min']:.1f} cm/min) |",
                  "| --- | ---: | ---: | ---: | ---: |"]
        lines += [f"| {n} | {e['mae']:.2f} | {e['rmse']:.2f} | {e['max']:.2f} | {e['lag_fastest_s']:.1f} |"
                  for n, e in result["filling"].items()]
        lines += ["", "![Fastest evaluation run](fastest-run.svg)", ""]
    else:
        lines += ["Rising water: **not measured**, at least two runs with ruler marks are needed. "
                  "Kalman is not shown, because it is tuned on these runs.", ""]
    if skipped:
        lines += ["Skipped runs: " + "; ".join(skipped) + ".", ""]
    return "\n".join(lines).rstrip() + "\n"


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ref-height", type=float, help="distance to the empty bottom measured before the calibration, cm")
    parser.add_argument("--calibration", type=Path, default=HERE / "data" / "calibration_raw.csv")
    parser.add_argument("--stand-dir", type=Path, default=ROOT / "data" / "stand")
    parser.add_argument("--simulate", action="store_true", help="use generated data, results are labelled simulation")
    parser.add_argument("--out", type=Path, help="default: results/stand or results/simulation")
    args = parser.parse_args(argv)

    if args.simulate:
        source, ref_height, skipped = "simulation", 35.0, []
        raw_points, raw_runs = simulate(seed=1)
        points, runs = [Point(*p) for p in raw_points], [Run(*r) for r in raw_runs]
    else:
        source, ref_height = "stand", args.ref_height
        if ref_height is None:
            parser.error("--ref-height is required for measurements")
        points = load_calibration(args.calibration, ref_height) if args.calibration.exists() else []
        runs, skipped = load_runs(args.stand_dir)
        if not points and not runs:
            print("Not measured: there are no calibration readings and no filling runs with marks yet.")
            return 1

    result = analyze(points, runs)
    out = args.out or HERE / "results" / source
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.md").write_text(report(result, source, ref_height, skipped), encoding="utf-8")
    (out / "summary.json").write_text(json.dumps({"source": source, "ref_height_cm": ref_height, **result}, indent=2) + "\n",
                                      encoding="utf-8")
    if result["calibration"]:
        (out / "errors.svg").write_text(bars_svg(result, source), encoding="utf-8")
    if result["filling"]:
        run = next(r for r in runs if r.run_id == result["fastest_run"]["run_id"])
        filters = make_filters(result["kalman"]["q"], result["kalman"]["r"])
        shown = {n: filters[n](run.pings) for n in ("median of 5", "Kalman")}
        (out / "fastest-run.svg").write_text(run_svg(run, shown, source), encoding="utf-8")
    print((out / "summary.md").read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
