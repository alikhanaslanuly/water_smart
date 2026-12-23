"""Reproducible water-level scenarios for the 25 cm laboratory vessel (simulation)."""

import math
import random
import statistics
from dataclasses import dataclass
from typing import Callable, Iterator, Optional

VESSEL_MAX_CM = 25.0
SENSOR_HEIGHT_CM = 35.0  # mounting height of A02YYUW above the bottom
PINGS_PER_READING = 5
NOISE_CM = 0.15


@dataclass(frozen=True)
class Reading:
    t_s: float
    raw_level_cm: Optional[float]
    level_cm: Optional[float]
    sensor_ok: bool

    @property
    def raw_distance_cm(self) -> Optional[float]:
        return None if self.raw_level_cm is None else round(SENSOR_HEIGHT_CM - self.raw_level_cm, 2)


def measure(rng: random.Random, t_s: float, true_level: float, noise: float = NOISE_CM, spike_rate: float = 0.0) -> Reading:
    """One reading: five pings, the first is the raw value, the median is the filtered level (FR-12)."""
    pings = []
    for _ in range(PINGS_PER_READING):
        value = true_level + rng.gauss(0.0, noise)
        if rng.random() < spike_rate:
            value += rng.choice((-6.0, 6.0))
        pings.append(min(VESSEL_MAX_CM, max(0.0, value)))
    return Reading(t_s, round(pings[0], 2), round(statistics.median(pings), 2), True)


def failed(t_s: float) -> Reading:
    return Reading(t_s, None, None, False)


Level = Callable[[float], float]


def _normal(rng: random.Random) -> Level:
    base, phase = rng.uniform(9.0, 11.0), rng.uniform(0.0, 6.0)
    return lambda t: base + 0.6 * math.sin(t / 35.0 + phase)


def _rise(low: float, high: float) -> Callable[[random.Random], Level]:
    def build(rng: random.Random) -> Level:
        start, rate = rng.uniform(5.5, 7.5), rng.uniform(low, high)
        return lambda t: start + rate * t

    return build


def _rapid_rise(rng: random.Random) -> Level:
    start, turn, rate = rng.uniform(5.5, 7.0), rng.uniform(80.0, 130.0), rng.uniform(0.10, 0.16)
    return lambda t: start + 0.015 * min(t, turn) + rate * max(0.0, t - turn)


def _drain(rng: random.Random) -> Level:
    start, rate = rng.uniform(21.0, 23.0), rng.uniform(0.045, 0.06)
    return lambda t: start - rate * t


def _rainstorm(rng: random.Random) -> Level:
    """Two bursts of rain fill the vessel while a constant share of the water drains away."""
    bursts = [
        (rng.uniform(60, 110), rng.uniform(20, 35), rng.uniform(0.08, 0.16)),
        (rng.uniform(170, 240), rng.uniform(20, 35), rng.uniform(0.12, 0.26)),
    ]
    base = rng.uniform(5.5, 7.5)
    levels = [base]

    def level(t: float) -> float:
        while len(levels) <= int(t) + 1:
            s = len(levels)
            inflow = sum(peak * math.exp(-(((s - centre) / width) ** 2)) for centre, width, peak in bursts)
            levels.append(levels[-1] + inflow - 0.003 * (levels[-1] - base))
        low = levels[int(t)]
        return low + (levels[int(t) + 1] - low) * (t - int(t))

    return level


PROFILES = {
    "normal": _normal,
    "rising": _rise(0.05, 0.07),
    "rapid_rise": _rapid_rise,
    "drain": _drain,
    "noisy": _rise(0.05, 0.07),
    "dropout": _rise(0.05, 0.07),
    "sensor_fault": _rise(0.05, 0.07),
    "rainstorm": _rainstorm,
}


def generate(name: str, seed: int, duration_s: float = 400.0, interval_s: float = 5.0) -> Iterator[Reading]:
    """Yield the readings of a scenario. The same arguments always give the same series.

    In "dropout" some readings are missing: the device did not measure at that moment.
    """
    if name not in PROFILES:
        raise ValueError(f"unknown scenario {name!r}, choose from {', '.join(PROFILES)}")
    rng = random.Random(f"{name}:{seed}")
    level = PROFILES[name](rng)
    gaps = [(start, start + rng.uniform(20, 40)) for start in (rng.uniform(60, 100), rng.uniform(200, 260))]
    for i in range(int(duration_s / interval_s)):
        t = i * interval_s
        in_gap = any(a <= t < b for a, b in gaps)
        if name == "noisy":
            reading = measure(rng, t, level(t), noise=0.45, spike_rate=0.05)
        else:
            reading = measure(rng, t, level(t))
        if name == "dropout" and in_gap:
            continue
        yield failed(t) if name == "sensor_fault" and in_gap else reading
