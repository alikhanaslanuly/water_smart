import csv
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

VARIANTS = ("baseline", "full")
FULL_ONLY_TASKS = ("T6", "T7", "T8")
INTERPRETATION_TASKS = ("T3", "T4", "T5")
T_CRITICAL_95 = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
    11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086,
}
SUS_COLUMNS = [f"q{i}" for i in range(1, 11)]


class DataError(Exception):
    pass


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def to_int(row, key, low, high, where):
    raw = (row.get(key) or "").strip()
    try:
        value = int(raw)
    except ValueError:
        raise DataError(f"{where}: '{key}' must be an integer, got '{raw}'")
    if not low <= value <= high:
        raise DataError(f"{where}: '{key}' must be between {low} and {high}, got {value}")
    return value


def to_float(row, key, where):
    raw = (row.get(key) or "").strip()
    try:
        value = float(raw)
    except ValueError:
        raise DataError(f"{where}: '{key}' must be a number, got '{raw}'")
    if value < 0:
        raise DataError(f"{where}: '{key}' must not be negative")
    return value


def sus_score(answers):
    if len(answers) != 10 or any(not 1 <= a <= 5 for a in answers):
        raise DataError("SUS needs ten answers between 1 and 5")
    total = sum((a - 1) if i % 2 == 0 else (5 - a) for i, a in enumerate(answers))
    return total * 2.5


def confidence_interval(values):
    n = len(values)
    mean = statistics.fmean(values)
    if n < 2:
        return mean, None
    sd = statistics.stdev(values)
    t = T_CRITICAL_95.get(n - 1, 2.0)
    half = t * sd / math.sqrt(n)
    return mean, (mean - half, mean + half)


def sign_test_p(positive, negative):
    n = positive + negative
    if n == 0:
        return 1.0
    k = min(positive, negative)
    tail = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def load_participants(rows):
    ids = set()
    for index, row in enumerate(rows, start=2):
        pid = (row.get("participant_id") or "").strip()
        if not pid:
            raise DataError(f"participants.csv line {index}: participant_id is empty")
        if pid in ids:
            raise DataError(f"participants.csv line {index}: duplicate participant_id {pid}")
        if (row.get("consent") or "").strip().lower() != "yes":
            raise DataError(f"participants.csv line {index}: {pid} has no recorded consent")
        ids.add(pid)
    return ids


def load_sus(rows, participants):
    scores = defaultdict(dict)
    for index, row in enumerate(rows, start=2):
        where = f"sus-responses.csv line {index}"
        pid = (row.get("participant_id") or "").strip()
        variant = (row.get("variant") or "").strip()
        if pid not in participants:
            raise DataError(f"{where}: unknown participant {pid}")
        if variant not in VARIANTS:
            raise DataError(f"{where}: variant must be one of {VARIANTS}")
        if variant in scores[pid]:
            raise DataError(f"{where}: duplicate SUS for {pid} / {variant}")
        scores[pid][variant] = sus_score([to_int(row, c, 1, 5, where) for c in SUS_COLUMNS])
    return scores


def load_tasks(rows, participants):
    out = []
    seen = set()
    for index, row in enumerate(rows, start=2):
        where = f"task-observations.csv line {index}"
        pid = (row.get("participant_id") or "").strip()
        variant = (row.get("variant") or "").strip()
        task = (row.get("task_id") or "").strip()
        if pid not in participants:
            raise DataError(f"{where}: unknown participant {pid}")
        if variant not in VARIANTS:
            raise DataError(f"{where}: variant must be one of {VARIANTS}")
        if task in FULL_ONLY_TASKS and variant != "full":
            raise DataError(f"{where}: {task} exists only in the full interface")
        if not task.startswith("T"):
            raise DataError(f"{where}: task_id must look like T1")
        key = (pid, variant, task)
        if key in seen:
            raise DataError(f"{where}: duplicate observation {key}")
        seen.add(key)
        out.append({
            "participant": pid, "variant": variant, "task": task,
            "success": to_int(row, "success", 0, 1, where),
            "time": to_float(row, "time_sec", where),
            "errors": to_int(row, "errors", 0, 99, where),
            "assisted": to_int(row, "assisted", 0, 1, where),
            "critical": to_int(row, "critical_misinterpretation", 0, 1, where),
            "seq": to_int(row, "seq", 1, 7, where),
        })
    return out


def task_sort_key(task):
    return int(task[1:]) if task[1:].isdigit() else 999


def build_report(participants_rows, sus_rows, task_rows):
    participants = load_participants(participants_rows)
    sus = load_sus(sus_rows, participants)
    tasks = load_tasks(task_rows, participants)
    lines = ["# Usability study results (generated)", "", f"Participants with consent: {len(participants)}", ""]
    if not 5 <= len(participants) <= 8:
        lines += [f"> Planned sample is 5–8 participants; this data set has {len(participants)}.", ""]

    lines += ["## SUS", "", "| Variant | n | Mean | SD | Median | Min | Max | 95% CI |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for variant in VARIANTS:
        values = [sus[p][variant] for p in sus if variant in sus[p]]
        if not values:
            lines.append(f"| {variant} | 0 | — | — | — | — | — | — |")
            continue
        mean, ci = confidence_interval(values)
        sd = statistics.stdev(values) if len(values) > 1 else float("nan")
        ci_text = f"{ci[0]:.1f} – {ci[1]:.1f}" if ci else "—"
        lines.append(f"| {variant} | {len(values)} | {mean:.1f} | {sd:.1f} | {statistics.median(values):.1f} | {min(values):.1f} | {max(values):.1f} | {ci_text} |")
    lines += ["", "Individual SUS scores:", "", "| Participant | Baseline | Full |", "| --- | --- | --- |"]
    for pid in sorted(sus):
        lines.append(f"| {pid} | {sus[pid].get('baseline', '—')} | {sus[pid].get('full', '—')} |")

    lines += ["", "## Tasks", "", "| Task | Variant | n | Success | Median time (s) | Errors | Assisted | Critical misinterpretations | Median SEQ |", "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    grouped = defaultdict(list)
    for obs in tasks:
        grouped[(obs["task"], obs["variant"])].append(obs)
    for (task, variant) in sorted(grouped, key=lambda k: (task_sort_key(k[0]), k[1])):
        g = grouped[(task, variant)]
        ok = sum(o["success"] for o in g)
        lines.append(
            f"| {task} | {variant} | {len(g)} | {ok}/{len(g)} ({100 * ok / len(g):.0f}%) | {statistics.median(o['time'] for o in g):.0f} | "
            f"{sum(o['errors'] for o in g)} | {sum(o['assisted'] for o in g)} | {sum(o['critical'] for o in g)} | {statistics.median(o['seq'] for o in g):.1f} |"
        )

    per = defaultdict(lambda: {"baseline": 0, "full": 0, "has": set()})
    for obs in tasks:
        if obs["task"] in INTERPRETATION_TASKS:
            per[obs["participant"]][obs["variant"]] += obs["critical"]
            per[obs["participant"]]["has"].add(obs["variant"])
    paired = {p: v for p, v in per.items() if v["has"] == set(VARIANTS)}
    fewer = sum(1 for v in paired.values() if v["full"] < v["baseline"])
    more = sum(1 for v in paired.values() if v["full"] > v["baseline"])
    same = len(paired) - fewer - more
    lines += [
        "", "## H-02: critical misinterpretations in T3–T5 (paired by participant)", "",
        f"Participants with both variants: {len(paired)}",
        f"Fewer with the full interface: {fewer}; more: {more}; equal: {same}",
        f"Exact two-sided sign test on the non-equal pairs: p = {sign_test_p(fewer, more):.3f}",
        "", "With at most eight participants this is a descriptive indicator. It is not evidence of a general effect, and the participants are not a random sample of operators.",
    ]
    return "\n".join(lines) + "\n"


def main(argv):
    folder = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parents[2] / "docs" / "evidence" / "usability"
    try:
        report = build_report(
            read_csv(folder / "participants.csv"),
            read_csv(folder / "sus-responses.csv"),
            read_csv(folder / "task-observations.csv"),
        )
    except (DataError, FileNotFoundError) as error:
        print(f"Cannot analyse: {error}", file=sys.stderr)
        return 1
    (folder / "results.md").write_text(report, encoding="utf-8")
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
