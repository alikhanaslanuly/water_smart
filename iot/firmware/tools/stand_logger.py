#!/usr/bin/env python3
"""Save raw pings of the stand to CSV (DIP-32, DIP-24). Needs: pip install pyserial

The board must run the firmware stand_logger_uart or stand_logger_trig_echo.

  fill       one filling run -> data/stand/<run_id>.csv
  calibrate  50 readings at known heights -> experiments/h1_filters/data/calibration_raw.csv

Existing measurements are never overwritten.
"""

import argparse
import csv
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Optional, TextIO, Tuple

ROOT = Path(__file__).resolve().parents[3]
FILL_COLUMNS = ["ts_utc", "t_ms", "raw_distance_cm", "raw_level_cm", "sensor_ok"]
CALIBRATION_COLUMNS = ["direction", "height_cm", "repeat", "ping", "ts_utc", "t_ms", "raw_distance_cm", "sensor_ok"]
HEIGHTS_CM = (5, 10, 15, 20, 25)
REPEATS_PER_DIRECTION = 5
LINE = re.compile(r"^P,(\d+),(\d+(?:\.\d+)?)?$")

Ping = Tuple[int, Optional[float]]


def parse_ping(line: str) -> Optional[Ping]:
    """'P,1200,22.40' -> (1200, 22.4); 'P,1200,' -> (1200, None); anything else -> None."""
    match = LINE.match(line.strip())
    if not match:
        return None
    return int(match[1]), float(match[2]) if match[2] else None


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def pings_from(port) -> Iterator[Ping]:
    """Endless stream of pings from an open serial port."""
    silent_since = time.monotonic()
    while True:
        ping = parse_ping(port.readline().decode("ascii", errors="replace"))
        if ping:
            silent_since = time.monotonic()
            yield ping
        elif time.monotonic() - silent_since > 5:
            raise SystemExit("No pings for 5 s. Check the port and that the stand_logger firmware is on the board.")


def write_fill(file: TextIO, pings: Iterator[Ping], ref_height_cm: float, duration_s: float) -> int:
    writer = csv.writer(file, lineterminator="\n")
    writer.writerow(FILL_COLUMNS)
    first = None
    rows = 0
    for t_ms, distance in pings:
        first = t_ms if first is None else first
        if t_ms - first > duration_s * 1000:
            break
        ok = distance is not None
        writer.writerow([utc_now(), t_ms - first, f"{distance:.2f}" if ok else "",
                         f"{ref_height_cm - distance:.2f}" if ok else "", "true" if ok else "false"])
        file.flush()
        rows += 1
        if rows % 10 == 0:
            print(f"\r{(t_ms - first) / 1000:6.1f} s, {rows} pings, distance {distance} cm   ", end="", flush=True)
    return rows


def cmd_fill(args: argparse.Namespace, port) -> None:
    path = args.out_dir / f"{args.run_id}.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    input("Start the video, show the ruler and this screen, then press Enter and open the water: ")
    port.reset_input_buffer()
    try:
        with path.open("x", newline="", encoding="utf-8") as file:
            write_fill(file, pings_from(port), args.ref_height, args.duration)
    except KeyboardInterrupt:
        pass
    except FileExistsError:
        raise SystemExit(f"{path} already exists. Measurements are not overwritten, use the next number.")
    print(f"\nsaved {path}\nNow add this run to runs.csv and its ruler marks from the video to marks.csv.")


def cmd_calibrate(args: argparse.Namespace, port) -> None:
    path = args.out
    path.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if path.exists():
        with path.open(encoding="utf-8", newline="") as file:
            done = {(r["direction"], float(r["height_cm"]), int(r["repeat"])) for r in csv.DictReader(file)}
    points = [("fill", h) for h in HEIGHTS_CM] + [("drain", h) for h in reversed(HEIGHTS_CM)]
    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        if not done:
            writer.writerow(CALIBRATION_COLUMNS)
        for direction, height in points:
            for repeat in range(1, REPEATS_PER_DIRECTION + 1):
                if (direction, float(height), repeat) in done:
                    continue
                input(f"{direction}: set the water to {height} cm by the ruler, wait until it is calm. "
                      f"Repeat {repeat} of {REPEATS_PER_DIRECTION}, press Enter: ")
                port.reset_input_buffer()
                port.readline()  # may be the rest of a cut line
                source = pings_from(port)
                rows = []
                for ping in range(1, args.pings + 1):
                    t_ms, distance = next(source)
                    ok = distance is not None
                    rows.append([direction, height, repeat, ping, utc_now(), t_ms, f"{distance:.2f}" if ok else "",
                                 "true" if ok else "false"])
                writer.writerows(rows)  # only a complete series is saved, so a break can be continued
                file.flush()
    print(f"saved {path}\nNow run: python experiments/h1_filters/analyze.py")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", required=True, help="COM5 on Windows, /dev/ttyUSB0 on Linux")
    commands = parser.add_subparsers(dest="command", required=True)

    fill = commands.add_parser("fill", help="record one filling run")
    fill.add_argument("--run-id", required=True, help="run_01, run_02 ...")
    fill.add_argument("--ref-height", type=float, required=True, help="distance to the empty bottom, cm")
    fill.add_argument("--duration", type=float, default=600, help="seconds; Ctrl+C stops earlier")
    fill.add_argument("--out-dir", type=Path, default=ROOT / "data" / "stand")
    fill.set_defaults(func=cmd_fill)

    calibrate = commands.add_parser("calibrate", help="5 heights, filling and draining, 5 repeats each")
    calibrate.add_argument("--pings", type=int, default=15, help="raw pings per reading")
    calibrate.add_argument("--out", type=Path, default=ROOT / "experiments/h1_filters/data/calibration_raw.csv")
    calibrate.set_defaults(func=cmd_calibrate)

    args = parser.parse_args()
    if args.command == "fill" and not re.fullmatch(r"run_\d{2,}", args.run_id):
        parser.error("--run-id must look like run_01")
    import serial  # here, so that the tests do not need pyserial

    with serial.Serial(args.port, 115200, timeout=1) as port:
        time.sleep(2)  # opening the port restarts most boards
        args.func(args, port)
    return 0


if __name__ == "__main__":
    sys.exit(main())
