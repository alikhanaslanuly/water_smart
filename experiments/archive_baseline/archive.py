"""Next-day forecast on the river archive: "same as today" against a linear trend.

The archive file is not in the repository. Pass its path:
    python experiments/archive_baseline/archive.py path/to/file.xlsx
Expected columns: river_name, post, date (YYYY-MM-DD), time (HH:MM), level in cm, discharge.
Only the Python standard library is used.
"""
import argparse
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from datetime import date, datetime, time, timedelta
from pathlib import Path

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
STEP = timedelta(hours=12)
HORIZON = timedelta(hours=24)
POINTS = 5  # readings used for the trend: two days, every 12 hours


def read_rows(path):
    """All worksheet rows as {column letter: text}."""
    with zipfile.ZipFile(path) as book:
        names = book.namelist()
        shared = []
        if "xl/sharedStrings.xml" in names:
            for item in ET.fromstring(book.read("xl/sharedStrings.xml")):
                shared.append("".join(t.text or "" for t in item.iter(NS + "t")))
        rows = []
        for name in sorted(n for n in names if re.fullmatch(r"xl/worksheets/[^/]+\.xml", n)):
            for row in ET.fromstring(book.read(name)).iter(NS + "row"):
                cells = {}
                for cell in row:
                    column = re.match("[A-Z]+", cell.get("r"))[0]
                    value = cell.find(NS + "v")
                    if value is None:
                        text = "".join(t.text or "" for t in cell.iter(NS + "t"))
                    elif cell.get("t") == "s":
                        text = shared[int(value.text)]
                    else:
                        text = value.text
                    cells[column] = text
                rows.append(cells)
    return rows


def levels(rows):
    """{time of reading: level in cm} from the rows below the header."""
    start = next(i for i, row in enumerate(rows) if row.get("A") == "river_name")
    result = {}
    for row in rows[start + 1:]:
        if row.get("E") in (None, ""):
            continue
        moment = datetime.combine(date.fromisoformat(row["C"]), time(int(row["D"][:2])))
        if moment in result:
            raise ValueError(f"two readings for {moment}")
        result[moment] = float(row["E"])
    return result


def trend(series, moment):
    """Level after HORIZON by least squares, or None if a reading is missing."""
    window = [(-k * 0.5, series.get(moment - k * STEP)) for k in range(POINTS)]
    if any(level is None for _, level in window):
        return None
    mean_x = sum(x for x, _ in window) / POINTS
    mean_y = sum(y for _, y in window) / POINTS
    slope = sum((x - mean_x) * (y - mean_y) for x, y in window) / sum((x - mean_x) ** 2 for x, _ in window)
    return series[moment] + slope * (HORIZON / timedelta(days=1))


def evaluate(series, select=lambda moment: True):
    """MAE of both methods on the same pairs."""
    same, linear = [], []
    for moment, level in series.items():
        actual = series.get(moment + HORIZON)
        forecast = trend(series, moment)
        if actual is None or forecast is None or not select(moment):
            continue
        same.append(abs(actual - level))
        linear.append(abs(actual - forecast))
    if not same:
        return {"pairs": 0}
    return {
        "pairs": len(same),
        "mae_same_as_today_cm": round(sum(same) / len(same), 2),
        "mae_linear_trend_cm": round(sum(linear) / len(linear), 2),
    }


def summary(series):
    rise, start = max((series[t + STEP] - level, t) for t, level in series.items() if t + STEP in series)
    top = max(series, key=series.get)
    return {
        "readings": len(series),
        "first": min(series).isoformat(),
        "last": max(series).isoformat(),
        "max_level_cm": series[top],
        "max_level_at": top.isoformat(),
        "largest_12h_rise_cm": rise,
        "largest_12h_rise_from": start.isoformat(),
        "all_days": evaluate(series),
        "flood_season_15mar_30apr": evaluate(series, lambda t: (3, 15) <= (t.month, t.day) <= (4, 30)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", type=Path)
    parser.add_argument("--out", type=Path, default=Path(__file__).parent / "results" / "summary.json")
    args = parser.parse_args()
    result = summary(levels(read_rows(args.file)))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
