import csv
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

WARN_CM = 15.0
CRIT_CM = 20.0
HORIZON_SEC = 60.0


@dataclass(frozen=True)
class Sample:
    t_s: float
    level_cm: Optional[float]
    sensor_ok: bool


@dataclass(frozen=True)
class Recording:
    run_id: str
    split: str
    source: str
    scenario: str
    samples: Tuple[Sample, ...]

    def first_critical_time(self, crit_cm: float = CRIT_CM) -> Optional[float]:
        for s in self.samples:
            if s.sensor_ok and s.level_cm is not None and s.level_cm >= crit_cm:
                return s.t_s
        return None


def _parse_bool(raw: str) -> bool:
    return str(raw).strip().lower() in {"1", "true", "yes", "ok"}


def _parse_float(raw: Optional[str]) -> Optional[float]:
    if raw is None:
        return None
    text = str(raw).strip()
    if text == "" or text.lower() in {"null", "none", "nan"}:
        return None
    return float(text)


def load_recording_csv(path: Path, split: str = "test", source: str = "simulation", scenario: str = "") -> Recording:
    samples: List[Sample] = []
    t0_epoch: Optional[float] = None
    t0_ms: Optional[float] = None

    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader):
            t_s: Optional[float] = None
            if "t_s" in row and row["t_s"] not in (None, ""):
                t_s = float(row["t_s"])
            elif "t_ms" in row and row["t_ms"] not in (None, ""):
                ms = float(row["t_ms"])
                if t0_ms is None:
                    t0_ms = ms
                t_s = (ms - t0_ms) / 1000.0
            elif "ts_utc" in row and row["ts_utc"]:
                dt = datetime.fromisoformat(row["ts_utc"].replace("Z", "+00:00"))
                ep = dt.timestamp()
                if t0_epoch is None:
                    t0_epoch = ep
                t_s = ep - t0_epoch
            else:
                t_s = idx * 5.0

            level: Optional[float] = None
            for col in ("water_level_cm", "level_cm", "raw_level_cm"):
                if col in row:
                    level = _parse_float(row[col])
                    if level is not None:
                        break

            ok_raw = row.get("sensor_ok", row.get("valid", "true"))
            sensor_ok = _parse_bool(ok_raw) if ok_raw is not None else True
            samples.append(Sample(t_s=t_s, level_cm=level if sensor_ok else None, sensor_ok=sensor_ok))

    samples.sort(key=lambda s: s.t_s)
    return Recording(
        run_id=path.stem,
        split=split,
        source=source,
        scenario=scenario or path.stem,
        samples=tuple(samples),
    )


def first_alert_threshold(rec: Recording, warn_cm: float = WARN_CM) -> Optional[float]:
    for s in rec.samples:
        if s.sensor_ok and s.level_cm is not None and s.level_cm >= warn_cm:
            return s.t_s
    return None


def _ols_slope(points: Sequence[Tuple[float, float]]) -> float:
    n = len(points)
    if n < 2:
        return 0.0
    mx = sum(x for x, _ in points) / n
    my = sum(y for _, y in points) / n
    denom = sum((x - mx) ** 2 for x, _ in points)
    if denom <= 1e-9:
        return 0.0
    return sum((x - mx) * (y - my) for x, y in points) / denom


def first_alert_linear_trend(
    rec: Recording,
    window: int = 6,
    min_slope: float = 0.04,
    confirm_k: int = 2,
    horizon_sec: float = HORIZON_SEC,
    warn_cm: float = WARN_CM,
    crit_cm: float = CRIT_CM,
) -> Optional[float]:
    valid: List[Tuple[float, float]] = []
    streak = 0
    for s in rec.samples:
        if not s.sensor_ok or s.level_cm is None:
            continue
        if s.level_cm >= warn_cm:
            return s.t_s
        valid.append((s.t_s, s.level_cm))
        if len(valid) > window:
            valid = valid[-window:]
        if len(valid) >= window:
            span = valid[-1][0] - valid[0][0]
            slope = _ols_slope(valid) if span > 0 and span <= window * 15.0 else 0.0
            projected = s.level_cm + slope * horizon_sec
            if slope >= min_slope and projected >= crit_cm:
                streak += 1
                if streak >= confirm_k:
                    return s.t_s
            else:
                streak = 0
    return None


def first_alert_holt(
    rec: Recording,
    alpha: float = 0.45,
    beta: float = 0.25,
    min_slope: float = 0.04,
    confirm_k: int = 2,
    horizon_sec: float = HORIZON_SEC,
    warn_cm: float = WARN_CM,
    crit_cm: float = CRIT_CM,
) -> Optional[float]:
    level_est: Optional[float] = None
    trend_est: float = 0.0
    prev_t: Optional[float] = None
    count = 0
    streak = 0

    for s in rec.samples:
        if not s.sensor_ok or s.level_cm is None:
            continue
        if s.level_cm >= warn_cm:
            return s.t_s
        if level_est is None or prev_t is None:
            level_est = s.level_cm
            prev_t = s.t_s
            count = 1
            continue

        dt = s.t_s - prev_t
        if dt <= 0:
            continue
        if dt > 30.0:
            level_est = s.level_cm
            trend_est = 0.0
            prev_t = s.t_s
            count = 1
            streak = 0
            continue

        prev_level = level_est
        pred = prev_level + trend_est * dt
        level_est = alpha * s.level_cm + (1.0 - alpha) * pred
        inst_slope = (level_est - prev_level) / dt
        trend_est = beta * inst_slope + (1.0 - beta) * trend_est
        prev_t = s.t_s
        count += 1

        if count >= 4:
            projected = level_est + trend_est * horizon_sec
            if trend_est >= min_slope and projected >= crit_cm:
                streak += 1
                if streak >= confirm_k:
                    return s.t_s
            else:
                streak = 0
    return None


@dataclass(frozen=True)
class MethodMetrics:
    method: str
    params: Dict[str, float]
    positive_runs: int
    negative_runs: int
    hits: int
    misses: int
    false_alarms: int
    miss_rate: float
    false_alarm_rate: float
    mean_lead_time_sec: Optional[float]
    median_lead_time_sec: Optional[float]
    lead_times_sec: Tuple[float, ...]


def evaluate_method(
    method: str,
    params: Dict[str, float],
    recordings: Iterable[Recording],
    alert_fn,
    crit_cm: float = CRIT_CM,
) -> MethodMetrics:
    pos = 0
    neg = 0
    hits = 0
    misses = 0
    false_alarms = 0
    leads: List[float] = []

    for rec in recordings:
        t_crit = rec.first_critical_time(crit_cm)
        t_alert = alert_fn(rec)
        if t_crit is not None:
            pos += 1
            if t_alert is not None and t_alert < t_crit:
                hits += 1
                leads.append(round(t_crit - t_alert, 2))
            else:
                misses += 1
        else:
            neg += 1
            if t_alert is not None:
                false_alarms += 1

    leads_sorted = sorted(leads)
    mean_lead = round(sum(leads_sorted) / len(leads_sorted), 2) if leads_sorted else None
    if not leads_sorted:
        med_lead = None
    else:
        mid = len(leads_sorted) // 2
        med_lead = (
            leads_sorted[mid]
            if len(leads_sorted) % 2 == 1
            else round((leads_sorted[mid - 1] + leads_sorted[mid]) / 2.0, 2)
        )

    return MethodMetrics(
        method=method,
        params=params,
        positive_runs=pos,
        negative_runs=neg,
        hits=hits,
        misses=misses,
        false_alarms=false_alarms,
        miss_rate=round(misses / pos, 4) if pos else 0.0,
        false_alarm_rate=round(false_alarms / neg, 4) if neg else 0.0,
        mean_lead_time_sec=mean_lead,
        median_lead_time_sec=med_lead,
        lead_times_sec=tuple(leads_sorted),
    )


def _objective(m: MethodMetrics) -> float:
    lead = m.mean_lead_time_sec if m.mean_lead_time_sec is not None else 0.0
    return lead - 120.0 * m.false_alarm_rate - 150.0 * m.miss_rate


def tune_linear_trend(train_recs: Sequence[Recording]) -> Dict[str, float]:
    best_params = {"window": 6, "min_slope": 0.04, "confirm_k": 2}
    best_score = -1e9
    for w in (4, 6, 8):
        for ms in (0.03, 0.05, 0.07):
            for ck in (2, 3):
                m = evaluate_method(
                    "linear_trend",
                    {"window": w, "min_slope": ms, "confirm_k": ck},
                    train_recs,
                    lambda r, w=w, ms=ms, ck=ck: first_alert_linear_trend(r, window=w, min_slope=ms, confirm_k=ck),
                )
                sc = _objective(m)
                if sc > best_score:
                    best_score = sc
                    best_params = {"window": w, "min_slope": ms, "confirm_k": ck}
    return best_params


def tune_holt(train_recs: Sequence[Recording]) -> Dict[str, float]:
    best_params = {"alpha": 0.45, "beta": 0.25, "min_slope": 0.04, "confirm_k": 2}
    best_score = -1e9
    for alpha in (0.3, 0.45, 0.6):
        for beta in (0.15, 0.25, 0.4):
            for ms in (0.03, 0.05, 0.07):
                for ck in (2, 3):
                    m = evaluate_method(
                        "holt",
                        {"alpha": alpha, "beta": beta, "min_slope": ms, "confirm_k": ck},
                        train_recs,
                        lambda r, a=alpha, b=beta, ms=ms, ck=ck: first_alert_holt(r, alpha=a, beta=b, min_slope=ms, confirm_k=ck),
                    )
                    sc = _objective(m)
                    if sc > best_score:
                        best_score = sc
                        best_params = {"alpha": alpha, "beta": beta, "min_slope": ms, "confirm_k": ck}
    return best_params
