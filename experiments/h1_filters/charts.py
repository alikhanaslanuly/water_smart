"""SVG charts without packages. Colours are checked for colour blindness."""

from html import escape
from typing import Dict, List, Optional, Sequence

INK, MUTED, GRID, DOT = "#191919", "#666666", "#e4e4e4", "#b0b0b0"
BLUE, ORANGE = "#257de0", "#f47230"


def _text(x: float, y: float, text: str, size: int = 12, color: str = MUTED, anchor: str = "start", weight: int = 400) -> str:
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="Segoe UI, DejaVu Sans, sans-serif" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{escape(text)}</text>')


def _svg(width: int, height: int, parts: Sequence[str]) -> str:
    return "\n".join([f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
                      f'<rect width="{width}" height="{height}" fill="#ffffff"/>', *parts, "</svg>"]) + "\n"


def _panel(x: float, title: str, values: Dict[str, float], digits: int) -> List[str]:
    label_w, bar_w = 140, 190
    top = max(max(values.values()), 1e-9)
    parts = [_text(x, 74, title, 13, INK, weight=600)]
    for i, (name, value) in enumerate(values.items()):
        y = 92 + i * 34
        w = max(1.0, bar_w * max(value, 0) / top)
        r = min(4.0, w / 2)
        parts.append(_text(x + label_w - 8, y + 14, name, anchor="end"))
        parts.append(f'<path d="M{x + label_w} {y} h{w - r:.1f} q{r:.1f} 0 {r:.1f} {r:.1f} v{20 - 2 * r:.1f} '
                     f'q0 {r:.1f} {-r:.1f} {r:.1f} h{r - w:.1f} z" fill="{BLUE}"/>')
        parts.append(_text(x + label_w + w + 6, y + 14, f"{value:.{digits}f}", color=INK))
    parts.append(f'<line x1="{x + label_w}" x2="{x + label_w}" y1="86" y2="{92 + len(values) * 34 - 8}" stroke="{MUTED}"/>')
    return parts


def bars_svg(result: dict, source: str) -> str:
    """Error on calm water next to the lag on the fastest run: a filter has to be good at both."""
    parts = [_text(24, 34, f"H1: error and lag of the filters ({source})", 16, INK, weight=600)]
    parts += _panel(24, "MAE on calm water, cm", {n: e["mae"] for n, e in result["calibration"].items()}, 2)
    if result["filling"]:
        parts += _panel(440, "Lag on the fastest run, s", {n: e["lag_fastest_s"] for n, e in result["filling"].items()}, 1)
    return _svg(840 if result["filling"] else 430, 240, parts)


def run_svg(run, shown: Dict[str, List[Optional[float]]], source: str) -> str:
    """Raw pings, two filters and ruler marks of one run."""
    left, right, top, bottom = 56, 800, 84, 380
    t_max = run.pings[-1][0]
    levels = [z for _, z in run.pings if z is not None] + [m for _, m in run.marks]
    lo, hi = min(levels) - 1, max(levels) + 1

    def sx(t: float) -> float:
        return left + (right - left) * t / t_max

    def sy(v: float) -> float:
        return bottom - (bottom - top) * (v - lo) / (hi - lo)

    parts = [_text(24, 34, f"H1: {run.run_id}, {run.rate * 60:.1f} cm/min ({source})", 16, INK, weight=600)]
    x = 24.0
    for name, color, kind in [("raw ping", DOT, "dot"), ("median of 5", BLUE, "line"), ("Kalman", ORANGE, "line"), ("ruler mark", INK, "ring")]:
        if kind == "line":
            parts.append(f'<line x1="{x}" x2="{x + 16}" y1="56" y2="56" stroke="{color}" stroke-width="2"/>')
        else:
            fill = "none" if kind == "ring" else color
            parts.append(f'<circle cx="{x + 8}" cy="56" r="4" fill="{fill}" stroke="{color}"/>')
        parts.append(_text(x + 22, 60, name))
        x += 120
    step = 5
    for v in range(int(lo // step + 1) * step, int(hi) + 1, step):
        parts.append(f'<line x1="{left}" x2="{right}" y1="{sy(v):.1f}" y2="{sy(v):.1f}" stroke="{GRID}"/>')
        parts.append(_text(left - 8, sy(v) + 4, str(v), anchor="end"))
    t_step = next(s for s in (5, 10, 20, 30, 60, 120, 300) if t_max / s <= 10)
    for t in range(0, int(t_max) + 1, t_step):
        parts.append(_text(sx(t), bottom + 20, str(t), anchor="middle"))
    parts.append(_text((left + right) / 2, bottom + 42, "time, s", anchor="middle"))
    parts.append(_text(left - 8, top - 8, "cm", anchor="end"))
    parts += [f'<circle cx="{sx(t):.1f}" cy="{sy(z):.1f}" r="2" fill="{DOT}"/>' for t, z in run.pings if z is not None]
    for (name, series), color in zip(shown.items(), (BLUE, ORANGE)):
        points = " ".join(f"{sx(t):.1f},{sy(y):.1f}" for (t, _), y in zip(run.pings, series) if y is not None)
        parts.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2"/>')
    parts += [f'<circle cx="{sx(t):.1f}" cy="{sy(m):.1f}" r="4" fill="none" stroke="{INK}"/>' for t, m in run.marks]
    return _svg(840, 440, parts)
