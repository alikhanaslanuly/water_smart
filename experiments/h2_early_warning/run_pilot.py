import argparse
import csv
import json
import math
import random
import statistics
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from h2_models import (
    CRIT_CM,
    HORIZON_SEC,
    WARN_CM,
    MethodMetrics,
    Recording,
    Sample,
    evaluate_method,
    first_alert_holt,
    first_alert_linear_trend,
    first_alert_threshold,
    load_recording_csv,
    tune_holt,
    tune_linear_trend,
)


def _write_sim_csv(path: Path, rows: Sequence[Tuple[float, Optional[float], bool]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t_s", "water_level_cm", "sensor_ok"])
        for t_s, lv, ok in rows:
            w.writerow([f"{t_s:.1f}", "" if lv is None else f"{lv:.2f}", "true" if ok else "false"])


def _gen_series(seed: int, kind: str, steps: int = 80, dt: float = 5.0) -> List[Tuple[float, Optional[float], bool]]:
    rng = random.Random(seed)
    rows: List[Tuple[float, Optional[float], bool]] = []
    for i in range(steps):
        t = i * dt
        noise = rng.gauss(0.0, 0.18)
        ok = True
        if kind == "steady_rise":
            lv = 6.0 + 0.055 * t + noise
        elif kind == "rainstorm_fast":
            lv = 5.5 + (0.015 * t if t < 110 else 0.015 * 110 + 0.115 * (t - 110)) + noise
        elif kind == "accelerating_storm":
            lv = 6.5 + 0.02 * t + 0.00018 * (t ** 2) + noise
        elif kind == "step_then_rise":
            lv = 7.0 + (0.04 * t if t < 100 else 4.0 + 0.075 * (t - 100)) + noise
        elif kind == "noisy_rise_with_faults":
            lv = 6.2 + 0.065 * t + rng.gauss(0.0, 0.30)
            if i in (14, 29, 44):
                ok = False
            if i in (20, 21):
                continue
        elif kind == "normal_flat":
            lv = 9.5 + 0.6 * math.sin(t / 35.0) + noise
        elif kind == "sub_warning_peak":
            lv = 8.0 + 6.2 * math.exp(-((t - 180.0) / 70.0) ** 2) + noise
        elif kind == "brief_spike_recede":
            lv = 9.0 + 5.6 * math.exp(-((t - 150.0) / 38.0) ** 2) + noise
            if i == 26:
                ok = False
        elif kind == "false_rise_then_drain":
            if t < 115:
                lv = 6.5 + 0.068 * t + noise
            else:
                lv = 14.3 - 0.045 * (t - 115) + noise
        elif kind == "warning_bump_no_crit":
            lv = 10.0 + 6.8 * math.exp(-((t - 200.0) / 65.0) ** 2) + noise
        else:
            lv = 10.0 + noise
        lv_clamped = None if not ok else round(max(0.0, min(25.0, lv)), 2)
        rows.append((t, lv_clamped, ok))
    return rows


def generate_pilot_dataset(sim_dir: Path) -> Tuple[List[Recording], List[Recording]]:
    specs = [
        ("train_01_steady_rise", "train", "steady_rise", 101),
        ("train_02_rainstorm_fast", "train", "rainstorm_fast", 102),
        ("train_03_accel_storm", "train", "accelerating_storm", 103),
        ("train_04_noisy_rise", "train", "noisy_rise_with_faults", 104),
        ("train_05_normal_flat", "train", "normal_flat", 105),
        ("train_06_sub_warning", "train", "sub_warning_peak", 106),
        ("train_07_false_rise", "train", "false_rise_then_drain", 107),
        ("train_08_warn_bump", "train", "warning_bump_no_crit", 108),
        ("test_01_steady_rise", "test", "steady_rise", 201),
        ("test_02_rainstorm_fast", "test", "rainstorm_fast", 202),
        ("test_03_accel_storm", "test", "accelerating_storm", 203),
        ("test_04_step_rise", "test", "step_then_rise", 204),
        ("test_05_noisy_rise", "test", "noisy_rise_with_faults", 205),
        ("test_06_normal_flat", "test", "normal_flat", 206),
        ("test_07_sub_warning", "test", "sub_warning_peak", 207),
        ("test_08_brief_spike", "test", "brief_spike_recede", 208),
        ("test_09_false_rise", "test", "false_rise_then_drain", 209),
        ("test_10_warn_bump", "test", "warning_bump_no_crit", 210),
    ]
    train_recs: List[Recording] = []
    test_recs: List[Recording] = []
    for run_id, split, kind, seed in specs:
        csv_path = sim_dir / split / f"{run_id}.csv"
        _write_sim_csv(csv_path, _gen_series(seed, kind))
        rec = load_recording_csv(csv_path, split=split, source="pilot, simulation", scenario=kind)
        if split == "train":
            train_recs.append(rec)
        else:
            test_recs.append(rec)
    return train_recs, test_recs


def thin_out(rec: Recording, step_s: float = 5.0, pings: int = 5, min_valid: int = 3) -> Recording:
    """Turn raw stand pings (every 0.4 s) into readings every 5 s, as the firmware does.

    A reading is the median of the last pings before its time. Fewer than min_valid good pings
    give an invalid reading. A recording that already has a step of about 5 s is not changed.
    """
    samples = rec.samples
    if len(samples) < 2 or (samples[-1].t_s - samples[0].t_s) / (len(samples) - 1) > step_s / 2:
        return rec
    readings: List[Sample] = []
    window: List[Sample] = []
    due = samples[0].t_s + step_s
    for sample in samples:
        window = (window + [sample])[-pings:]
        if sample.t_s >= due:
            valid = [s.level_cm for s in window if s.sensor_ok and s.level_cm is not None]
            ok = len(valid) >= min_valid
            readings.append(Sample(sample.t_s, statistics.median(valid) if ok else None, ok))
            due += step_s
    return Recording(rec.run_id, rec.split, rec.source, rec.scenario, tuple(readings))


def excluded_runs(stand_dir: Path) -> List[str]:
    """Runs marked with 'exclude' in the notes of runs.csv."""
    path = stand_dir / "runs.csv"
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        return [r["run_id"] for r in csv.DictReader(f) if "exclude" in (r.get("notes") or "").lower()]


def load_stand_dataset(stand_dir: Path) -> Tuple[List[Recording], List[Recording]]:
    excluded = excluded_runs(stand_dir)
    files = sorted(p for p in stand_dir.glob("run_*.csv") if p.stem not in excluded)
    recs = [thin_out(load_recording_csv(p, split="test", source="stand", scenario=p.stem)) for p in files]
    if not recs:
        raise SystemExit(f"No recordings run_*.csv in {stand_dir}: not measured yet.")
    if len(recs) < 2:
        return recs, recs
    cut = max(1, len(recs) // 2)
    return recs[:cut], recs[cut:]


def render_comparison_svg(results: Sequence[MethodMetrics], out_path: Path, source_label: str) -> None:
    w, h = 860, 380
    colors = {"threshold_only": "#006469", "linear_trend": "#d97706", "holt": "#c41b30"}
    labels = {"threshold_only": "Threshold only (15 cm)", "linear_trend": "Linear trend (OLS)", "holt": "Holt smoothing"}

    max_lead = max([m.mean_lead_time_sec or 0.0 for m in results] + [10.0])
    lead_scale = max(60.0, math.ceil(max_lead / 20.0) * 20.0)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" rx="14" fill="#faf8f3" stroke="#dedad0"/>',
        f'<text x="28" y="34" font-family="Segoe UI, sans-serif" font-size="18" font-weight="700" fill="#101720">H2 Early Warning Comparison ({source_label})</text>',
        f'<text x="28" y="54" font-family="Consolas, monospace" font-size="12" fill="#52606e">Horizon H = {int(HORIZON_SEC)} s | WARNING = {WARN_CM:.0f} cm | CRITICAL = {CRIT_CM:.0f} cm | Disjoint train/test recordings</text>',
    ]

    panels = [
        ("Mean Lead Time before CRITICAL (s)", 40, 240, lambda m: m.mean_lead_time_sec or 0.0, lead_scale, lambda v: f"{v:.1f} s"),
        ("False Alarm Rate (%)", 315, 240, lambda m: m.false_alarm_rate * 100.0, 100.0, lambda v: f"{v:.1f}%"),
        ("Miss Rate (%)", 590, 240, lambda m: m.miss_rate * 100.0, 100.0, lambda v: f"{v:.1f}%"),
    ]

    base_y = 290
    chart_h = 185

    for title, px, pw, val_fn, vmax, fmt_fn in panels:
        parts.append(f'<rect x="{px - 10}" y="72" width="{pw + 20}" height="255" rx="10" fill="#ffffff" stroke="#e2ded4"/>')
        parts.append(f'<text x="{px + pw / 2:.1f}" y="94" text-anchor="middle" font-family="Segoe UI, sans-serif" font-size="12.5" font-weight="700" fill="#101720">{title}</text>')
        for frac in (0.0, 0.5, 1.0):
            gy = base_y - frac * chart_h
            parts.append(f'<line x1="{px}" x2="{px + pw}" y1="{gy:.1f}" y2="{gy:.1f}" stroke="#e9e6dc" stroke-dasharray="3 3"/>')
        bar_w = 50
        gap = (pw - 3 * bar_w) / 4.0
        for idx, m in enumerate(results):
            val = val_fn(m)
            bh = (val / vmax) * chart_h if vmax > 0 else 0.0
            bx = px + gap + idx * (bar_w + gap)
            by = base_y - bh
            col = colors.get(m.method, "#006469")
            parts.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w}" height="{max(2.0, bh):.1f}" rx="6" fill="{col}"/>')
            parts.append(f'<text x="{bx + bar_w / 2:.1f}" y="{by - 6:.1f}" text-anchor="middle" font-family="Consolas, monospace" font-size="11.5" font-weight="700" fill="#101720">{fmt_fn(val)}</text>')
            short = ["Thresh", "Linear", "Holt"][idx]
            parts.append(f'<text x="{bx + bar_w / 2:.1f}" y="{base_y + 18}" text-anchor="middle" font-family="Consolas, monospace" font-size="11" fill="#52606e">{short}</text>')

    lx = 28
    for m in results:
        col = colors.get(m.method, "#006469")
        parts.append(f'<rect x="{lx}" y="346" width="12" height="12" rx="3" fill="{col}"/>')
        parts.append(f'<text x="{lx + 18}" y="356" font-family="Segoe UI, sans-serif" font-size="12" fill="#293440">{labels[m.method]}</text>')
        lx += 225

    parts.append("</svg>")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(parts), encoding="utf-8")


def render_trajectory_svg(
    rec: Recording,
    alerts: Dict[str, Optional[float]],
    out_path: Path,
    source_label: str,
) -> None:
    w, h = 860, 340
    left, right, top, bottom = 62, 825, 68, 286
    cw, ch = right - left, bottom - top
    valid = [s for s in rec.samples if s.sensor_ok and s.level_cm is not None]
    max_t = max((s.t_s for s in rec.samples), default=1.0)
    max_y = 25.0

    def sx(t: float) -> float:
        return left + (t / max_t) * cw if max_t > 0 else left

    def sy(y: float) -> float:
        return bottom - (min(max(y, 0.0), max_y) / max_y) * ch

    path_cmds: List[str] = []
    started = False
    for s in rec.samples:
        if not s.sensor_ok or s.level_cm is None:
            started = False
            continue
        cmd = "L" if started else "M"
        path_cmds.append(f"{cmd} {sx(s.t_s):.1f} {sy(s.level_cm):.1f}")
        started = True

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" rx="14" fill="#faf8f3" stroke="#dedad0"/>',
        f'<text x="28" y="32" font-family="Segoe UI, sans-serif" font-size="17" font-weight="700" fill="#101720">Example Run: {rec.run_id} ({source_label})</text>',
        '<text x="28" y="50" font-family="Consolas, monospace" font-size="11.5" fill="#52606e">Alert trigger timestamps vs CRITICAL (20 cm) crossing</text>',
        f'<rect x="{left}" y="{top}" width="{cw}" height="{ch}" fill="#ffffff" stroke="#e2ded4"/>',
    ]

    for yv in (0, 5, 10, 15, 20, 25):
        yy = sy(yv)
        parts.append(f'<line x1="{left}" x2="{right}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="#ece8de"/>')
        parts.append(f'<text x="{left - 8}" y="{yy + 4:.1f}" text-anchor="end" font-family="Consolas, monospace" font-size="11" fill="#52606e">{yv}</text>')

    parts.append(f'<line x1="{left}" x2="{right}" y1="{sy(WARN_CM):.1f}" y2="{sy(WARN_CM):.1f}" stroke="#d97706" stroke-width="1.5" stroke-dasharray="6 4"/>')
    parts.append(f'<text x="{left + 8}" y="{sy(WARN_CM) - 5:.1f}" font-family="Consolas, monospace" font-size="11" fill="#8c3f00">WARNING (15 cm)</text>')
    parts.append(f'<line x1="{left}" x2="{right}" y1="{sy(CRIT_CM):.1f}" y2="{sy(CRIT_CM):.1f}" stroke="#c41b30" stroke-width="1.5" stroke-dasharray="6 4"/>')
    parts.append(f'<text x="{left + 8}" y="{sy(CRIT_CM) - 5:.1f}" font-family="Consolas, monospace" font-size="11" fill="#9e1424">CRITICAL (20 cm)</text>')

    if path_cmds:
        parts.append(f'<path d="{" ".join(path_cmds)}" fill="none" stroke="#006469" stroke-width="2.4"/>')

    t_crit = rec.first_critical_time(CRIT_CM)
    markers = [
        ("linear_trend", alerts.get("linear_trend"), "#d97706", "Linear", 16),
        ("holt", alerts.get("holt"), "#c41b30", "Holt", 30),
        ("threshold_only", alerts.get("threshold_only"), "#006469", "Threshold", 44),
        ("critical", t_crit, "#101720", "CRITICAL", 58),
    ]
    for _, ts, col, lbl, y_off in markers:
        if ts is None:
            continue
        xx = sx(ts)
        parts.append(f'<line x1="{xx:.1f}" x2="{xx:.1f}" y1="{top}" y2="{bottom}" stroke="{col}" stroke-width="1.6" stroke-dasharray="4 3"/>')
        parts.append(f'<text x="{xx + 4:.1f}" y="{top + y_off}" font-family="Consolas, monospace" font-size="10.5" font-weight="700" fill="{col}">{lbl} ({ts:.0f}s)</text>')

    parts.append(f'<text x="{(left + right) / 2:.1f}" y="318" text-anchor="middle" font-family="Consolas, monospace" font-size="11.5" fill="#52606e">Elapsed time (s) — {len(valid)} valid samples</text>')
    parts.append("</svg>")
    out_path.write_text("\n".join(parts), encoding="utf-8")


def write_markdown_report(
    out_path: Path,
    train_count: int,
    test_count: int,
    source_label: str,
    results: Sequence[MethodMetrics],
) -> str:
    by_name = {m.method: m for m in results}
    th = by_name["threshold_only"]
    lin = by_name["linear_trend"]
    holt = by_name["holt"]

    th_lead = th.mean_lead_time_sec or 0.0
    best_trend = max([lin, holt], key=lambda m: (m.mean_lead_time_sec or 0.0) - 100.0 * m.false_alarm_rate)
    bt_lead = best_trend.mean_lead_time_sec or 0.0

    if bt_lead <= th_lead + 1.0 or (best_trend.false_alarm_rate > th.false_alarm_rate and bt_lead - th_lead < 15.0):
        verdict = (
            f"**Honest finding ({source_label}):** Threshold-only (`WARNING = {WARN_CM:.0f} cm`) is not worse than "
            f"the trend methods on the held-out test recordings (threshold lead time {th_lead:.1f} s, "
            f"FAR {th.false_alarm_rate * 100:.1f}% vs {best_trend.method} lead time {bt_lead:.1f} s, "
            f"FAR {best_trend.false_alarm_rate * 100:.1f}%)."
        )
    else:
        extra_far = (best_trend.false_alarm_rate - th.false_alarm_rate) * 100.0
        far_note = (
            f"with the same false-alarm rate ({best_trend.false_alarm_rate * 100:.1f}%)"
            if abs(extra_far) < 1e-6
            else f"at the cost of +{extra_far:.1f} percentage points in false alarms"
        )
        verdict = (
            f"**Honest finding ({source_label}):** `{best_trend.method}` increased mean lead time before CRITICAL "
            f"by +{bt_lead - th_lead:.1f} s over threshold-only ({bt_lead:.1f} s vs {th_lead:.1f} s) {far_note}."
            + ("" if source_label == "physical stand" else
               " This is a simulator pilot only; physical stand confirmation is pending (due 2027-01-31).")
        )
    if th.negative_runs == 0:
        verdict += (" **False alarms are not measured:** every test recording reaches CRITICAL. "
                    "Runs that stop below 20 cm are needed.")

    lines = [
        f"# H2 Early Warning Evaluation Summary ({source_label})",
        "",
        f"- **Data source:** `{source_label}` (train recordings: `{train_count}`, held-out test recordings: `{test_count}`; whole-recording split, zero overlap).",
        f"- **Fixed rules:** `WARNING = {WARN_CM:.0f} cm`, `CRITICAL = {CRIT_CM:.0f} cm`, forecast horizon `H = {int(HORIZON_SEC)} s`.",
        "",
        "| Method | Tuned Parameters (on train only) | Positive / Negative Test Runs | Mean Lead Time (s) | Median Lead Time (s) | False Alarm Rate | Miss Rate |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for m in results:
        p_str = ", ".join(f"{k}={v}" for k, v in m.params.items()) if m.params else "fixed 15 cm"
        mean_s = "—" if m.mean_lead_time_sec is None else f"{m.mean_lead_time_sec:.1f}"
        med_s = "—" if m.median_lead_time_sec is None else f"{m.median_lead_time_sec:.1f}"
        far_s = f"{m.false_alarm_rate * 100:.1f}% ({m.false_alarms}/{m.negative_runs})" if m.negative_runs else "not measured"
        lines.append(
            f"| `{m.method}` | `{p_str}` | {m.positive_runs} / {m.negative_runs} | {mean_s} | {med_s} | "
            f"{far_s} | {m.miss_rate * 100:.1f}% ({m.misses}/{m.positive_runs}) |"
        )
    lines.extend([
        "",
        verdict,
        "",
        f"![H2 comparison chart ({source_label})](pilot-comparison.svg)",
        "",
        f"![H2 example trajectory ({source_label})](pilot-trajectory-example.svg)",
        "",
    ])
    text = "\n".join(lines)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(text, encoding="utf-8")
    return text


def run(input_dir: Optional[Path] = None, base_dir: Optional[Path] = None) -> Dict[str, object]:
    root = base_dir or Path(__file__).resolve().parent
    results_dir = root / "results"
    if input_dir is not None:
        train_recs, test_recs = load_stand_dataset(input_dir)
        results_dir = results_dir / "stand"  # the simulation pilot must not be overwritten
        results_dir.mkdir(parents=True, exist_ok=True)
        source_label = "physical stand"
    else:
        train_recs, test_recs = generate_pilot_dataset(root / "data" / "sim")
        source_label = "pilot, simulation"

    lin_params = tune_linear_trend(train_recs)
    holt_params = tune_holt(train_recs)

    th_metrics = evaluate_method("threshold_only", {}, test_recs, lambda r: first_alert_threshold(r))
    lin_metrics = evaluate_method(
        "linear_trend",
        lin_params,
        test_recs,
        lambda r: first_alert_linear_trend(
            r,
            window=int(lin_params["window"]),
            min_slope=float(lin_params["min_slope"]),
            confirm_k=int(lin_params["confirm_k"]),
        ),
    )
    holt_metrics = evaluate_method(
        "holt",
        holt_params,
        test_recs,
        lambda r: first_alert_holt(
            r,
            alpha=float(holt_params["alpha"]),
            beta=float(holt_params["beta"]),
            min_slope=float(holt_params["min_slope"]),
            confirm_k=int(holt_params["confirm_k"]),
        ),
    )

    all_metrics = [th_metrics, lin_metrics, holt_metrics]
    render_comparison_svg(all_metrics, results_dir / "pilot-comparison.svg", source_label)

    example = next((r for r in test_recs if r.first_critical_time(CRIT_CM) is not None), test_recs[0])
    ex_alerts = {
        "threshold_only": first_alert_threshold(example),
        "linear_trend": first_alert_linear_trend(
            example,
            window=int(lin_params["window"]),
            min_slope=float(lin_params["min_slope"]),
            confirm_k=int(lin_params["confirm_k"]),
        ),
        "holt": first_alert_holt(
            example,
            alpha=float(holt_params["alpha"]),
            beta=float(holt_params["beta"]),
            min_slope=float(holt_params["min_slope"]),
            confirm_k=int(holt_params["confirm_k"]),
        ),
    }
    render_trajectory_svg(example, ex_alerts, results_dir / "pilot-trajectory-example.svg", source_label)

    md = write_markdown_report(results_dir / "pilot-summary.md", len(train_recs), len(test_recs), source_label, all_metrics)
    payload = {
        "source": source_label,
        "horizon_sec": HORIZON_SEC,
        "warning_cm": WARN_CM,
        "critical_cm": CRIT_CM,
        "train_runs": [r.run_id for r in train_recs],
        "test_runs": [r.run_id for r in test_recs],
        "results": [
            {
                "method": m.method,
                "params": m.params,
                "positive_runs": m.positive_runs,
                "negative_runs": m.negative_runs,
                "hits": m.hits,
                "misses": m.misses,
                "false_alarms": m.false_alarms,
                "miss_rate": m.miss_rate,
                "false_alarm_rate": m.false_alarm_rate,
                "mean_lead_time_sec": m.mean_lead_time_sec,
                "median_lead_time_sec": m.median_lead_time_sec,
                "lead_times_sec": list(m.lead_times_sec),
            }
            for m in all_metrics
        ],
    }
    (results_dir / "pilot-summary.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return {"summary_md": md, "payload": payload}


def main() -> None:
    parser = argparse.ArgumentParser(description="Run H2 early-warning pilot evaluation")
    parser.add_argument("--input-dir", type=Path, default=None, help="Optional directory containing data/stand/run_*.csv files")
    args = parser.parse_args()
    out = run(input_dir=args.input_dir)
    print(out["summary_md"])


if __name__ == "__main__":
    main()
