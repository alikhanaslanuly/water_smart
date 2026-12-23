"""Generated pings in the shape of the stand data. Only to check the calculation, NOT a measurement."""

import random
from typing import List, Optional, Tuple

PING_S = 0.4
HEIGHTS_CM = (5, 10, 15, 20, 25)


def _ping(rng: random.Random, level: float) -> Optional[float]:
    if rng.random() < 0.02:
        return None  # lost echo
    spike = rng.choice((-5.0, 5.0)) if rng.random() < 0.03 else 0.0
    return round(level + rng.gauss(0.0, 0.25) + spike, 2)


def simulate(seed: int) -> Tuple[List[tuple], List[tuple]]:
    """50 calibration readings of 15 pings and 10 runs: 7 slow, 2 fast, 1 with a stop."""
    rng = random.Random(seed)
    points = [
        (direction, float(h), repeat, [(i * PING_S, _ping(rng, h)) for i in range(15)])
        for direction in ("fill", "drain") for h in HEIGHTS_CM for repeat in range(1, 6)
    ]
    runs = []
    for n in range(1, 11):
        fast, stop = n in (8, 9), n == 10
        rate = rng.uniform(0.25, 0.35) if fast else rng.uniform(0.06, 0.09)
        rise_s, pause_s = 18.0 / rate, 40.0 if stop else 0.0

        def level(t: float) -> float:
            if stop and t > rise_s / 2:
                t = max(rise_s / 2, t - pause_s)
            return 5.0 + rate * min(t, rise_s)

        def time_of(mark: float) -> float:
            t = (mark - 5.0) / rate
            return t + pause_s if t > rise_s / 2 else t

        steps = int((rise_s + pause_s) / PING_S)
        pings = [(i * PING_S, _ping(rng, level(i * PING_S))) for i in range(steps)]
        marks = [(time_of(m) + rng.gauss(0.0, 0.1), float(m)) for m in range(6, 23)]
        if stop:  # the ruler level before and after the stop is seen on the video too
            marks += [(rise_s / 2, level(rise_s / 2)), (rise_s / 2 + pause_s, level(rise_s / 2))]
        runs.append((f"sim_{n:02d}", pings, sorted(marks)))
    return points, runs
