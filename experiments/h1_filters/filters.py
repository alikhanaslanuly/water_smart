"""Four ways to turn raw pings into a level (H1). Every filter sees one ping at a time.

A ping is (t_s, level_cm), level_cm is None when there was no echo. The output is None until
the first valid ping; after a missing ping the previous output stays.
"""

import math
import statistics
from collections import deque
from typing import Callable, Dict, List, Optional, Sequence, Tuple

Ping = Tuple[float, Optional[float]]
Series = List[Optional[float]]

WINDOW = 5  # the same as in the firmware


def raw(pings: Sequence[Ping]) -> Series:
    return _windowed(pings, 1, lambda values: values[-1])


def median5(pings: Sequence[Ping]) -> Series:
    return _windowed(pings, WINDOW, statistics.median)


def moving_average5(pings: Sequence[Ping]) -> Series:
    return _windowed(pings, WINDOW, statistics.fmean)


def _windowed(pings: Sequence[Ping], size: int, combine: Callable) -> Series:
    window: deque = deque(maxlen=size)
    out: Series = []
    for _, level in pings:
        if level is not None:
            window.append(level)
        out.append(combine(window) if window else None)
    return out


def kalman(pings: Sequence[Ping], q: float, r: float) -> Series:
    """Level and rate of change as the state. q: how fast the rate may change, r: variance of a ping."""
    out: Series = []
    x = v = 0.0
    p11 = p12 = p22 = 0.0
    last: Optional[float] = None
    for t, z in pings:
        if last is None:
            if z is None:
                out.append(None)
                continue
            x, v, p11, p12, p22, last = z, 0.0, r, 0.0, 1.0, t
            out.append(x)
            continue
        dt = t - last
        last = t
        x += v * dt
        p11, p12, p22 = (p11 + 2 * dt * p12 + dt * dt * p22 + q * dt ** 3 / 3,
                         p12 + dt * p22 + q * dt * dt / 2,
                         p22 + q * dt)
        if z is not None:
            s = p11 + r
            k1, k2 = p11 / s, p12 / s
            residual = z - x
            x += k1 * residual
            v += k2 * residual
            p11, p12, p22 = (1 - k1) * p11, (1 - k1) * p12, p22 - k2 * p12
        out.append(x)
    return out


def tuning_grid() -> List[Tuple[float, float]]:
    return [(10.0 ** a, 10.0 ** b) for a in (-6, -5, -4, -3, -2, -1) for b in (-2, -1.5, -1, -0.5, 0, 0.5)]


def make_filters(q: float, r: float) -> Dict[str, Callable[[Sequence[Ping]], Series]]:
    return {
        "raw": raw,
        "median of 5": median5,
        "moving average of 5": moving_average5,
        "Kalman": lambda pings: kalman(pings, q, r),
    }


def errors(pairs: Sequence[Tuple[float, float]]) -> Dict[str, float]:
    """MAE, RMSE, largest error and mean signed error of (estimate, reference) pairs."""
    diff = [a - b for a, b in pairs]
    return {
        "n": len(diff),
        "mae": statistics.fmean(abs(d) for d in diff),
        "rmse": math.sqrt(statistics.fmean(d * d for d in diff)),
        "max": max(abs(d) for d in diff),
        "bias": statistics.fmean(diff),
    }
