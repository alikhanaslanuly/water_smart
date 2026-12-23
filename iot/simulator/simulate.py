#!/usr/bin/env python3
"""Smart Drainage simulator: sends readings to the API or exports them to CSV. Python 3.9+, no packages."""

import argparse
import csv
import os
import random
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from scenarios import PROFILES, failed, generate, measure
from sender import Sender

EXPORT_START = datetime(2026, 12, 24, 0, 0, 0, tzinfo=timezone.utc)
CSV_COLUMNS = ["ts_utc", "t_ms", "raw_distance_cm", "raw_level_cm", "sensor_ok"]


def log(text: str) -> None:
    print(f"{datetime.now():%H:%M:%S} {text}", flush=True)


def export(name: str, seed: int, path: Path, duration_s: float, interval_s: float) -> int:
    """Write a scenario in the format of the physical stand (data/stand/run_XX.csv)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = 0
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(CSV_COLUMNS)
        for r in generate(name, seed, duration_s, interval_s):
            stamp = (EXPORT_START + timedelta(seconds=r.t_s)).isoformat(timespec="milliseconds").replace("+00:00", "Z")
            writer.writerow([
                stamp, round(r.t_s * 1000),
                "" if r.raw_distance_cm is None else f"{r.raw_distance_cm:.2f}",
                "" if r.raw_level_cm is None else f"{r.raw_level_cm:.2f}",
                "true" if r.sensor_ok else "false",
            ])
            rows += 1
    return rows


def cmd_export(args: argparse.Namespace) -> int:
    for name in args.scenario or PROFILES:
        for seed in args.seed:
            path = args.out_dir / f"run_sim_{name}_s{seed}.csv"
            print(f"{path}: {export(name, seed, path, args.duration, args.interval)} rows (simulation)")
    return 0


def make_sender(args: argparse.Namespace, buffered: bool) -> Sender:
    log(f"SIMULATION: device {args.device_id} -> {args.api_url}")
    return Sender(args.api_url, args.api_key, args.device_id, buffered, log).start()


def finish(sender: Sender) -> int:
    log("sending the rest of the buffer")
    sender.flush(60)
    sender.stop()
    log(f"generated {len(sender.packets)}, still in buffer {sender.pending()}, lost {sender.lost()}")
    return 1 if sender.unauthorized or sender.pending() else 0


def cmd_run(args: argparse.Namespace) -> int:
    sender = make_sender(args, not args.no_buffer)
    log(f"scenario {args.scenario}, seed {args.seed}")
    try:
        while not sender.unauthorized:
            start = time.monotonic()
            for reading in generate(args.scenario, args.seed, args.duration, args.interval):
                time.sleep(max(0.0, start + reading.t_s - time.monotonic()))
                if sender.unauthorized:
                    break
                sender.add(reading)
            time.sleep(max(0.0, start + args.duration - time.monotonic()))
            if not args.loop:
                break
    except KeyboardInterrupt:
        log("stopped by user")
    return finish(sender)


class DemoDevice:
    """Device whose vessel, Wi-Fi and sensor are controlled by the demo script."""

    RISE_CM_PER_S = 0.1

    def __init__(self, sender: Sender, interval_s: float, seed: int):
        self.sender = sender
        self.interval_s = interval_s
        self.target_cm = 11.0
        self.sensor_connected = True
        self._level_cm = 11.0
        self._rng = random.Random(seed)
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self) -> None:
        start = time.monotonic()
        step = 0
        while not self._stop.wait(max(0.0, start + step * self.interval_s - time.monotonic())):
            change = self.RISE_CM_PER_S * self.interval_s
            self._level_cm += max(-change, min(change, self.target_cm - self._level_cm))
            t = step * self.interval_s
            self.sender.add(measure(self._rng, t, self._level_cm, noise=0.05) if self.sensor_connected else failed(t))
            step += 1

    def stop(self) -> None:
        self._stop.set()
        self._thread.join()


def cmd_demo(args: argparse.Namespace) -> int:
    sender = make_sender(args, True)
    device = DemoDevice(sender, args.interval, args.seed)
    steps = [
        ("Step 1. Normal level, about 11 cm", 40, lambda: None),
        ("Steps 2-4. Water rises: forecast, WARNING at 15 cm, CRITICAL at 20 cm, simulated pump ON",
         130, lambda: setattr(device, "target_cm", 21.5)),
        ("Step 5. Wi-Fi is off: OFFLINE after 15 s, pump INHIBITED", 45, lambda: sender.set_network(False)),
        ("Step 6. Wi-Fi is back: the buffer is delivered, the gap in the chart is filled", 50, lambda: sender.set_network(True)),
        ("Step 7. Sensor disconnected, board online: NO_DATA after 15 s", 45, lambda: setattr(device, "sensor_connected", False)),
    ]
    try:
        for title, seconds, action in steps:
            print(f"\n=== {title}", flush=True)
            action()
            if args.auto:
                time.sleep(seconds)
            else:
                input(f"    Press Enter for the next step (suggested after {seconds} s)\n")
            if sender.unauthorized:
                break
    except (KeyboardInterrupt, EOFError):
        log("demo stopped by user")
    device.stop()
    return finish(sender)


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    connection = argparse.ArgumentParser(add_help=False)
    connection.add_argument("--api-url", default=os.environ.get("SIM_API_URL", "http://localhost:8080"), help="API address without /api/v1")
    connection.add_argument("--api-key", default=os.environ.get("DEVICE_API_KEY", "change-me-device-key"))
    connection.add_argument("--device-id", default=os.environ.get("DEVICE_ID", "esp32-001"))
    connection.add_argument("--interval", type=float, default=5.0, help="seconds between readings")

    run = commands.add_parser("run", parents=[connection], help="send one scenario in real time")
    run.add_argument("--scenario", choices=PROFILES, default="normal")
    run.add_argument("--seed", type=int, default=1)
    run.add_argument("--duration", type=float, default=400.0)
    run.add_argument("--loop", action="store_true", help="repeat the scenario until stopped")
    run.add_argument("--no-buffer", action="store_true", help="one attempt per reading, for H3")
    run.set_defaults(func=cmd_run)

    demo = commands.add_parser("demo", parents=[connection], help="demo steps of the pre-defense, next step by Enter")
    demo.add_argument("--auto", action="store_true", help="change steps by timer, about 5 minutes")
    demo.add_argument("--seed", type=int, default=1)
    demo.set_defaults(func=cmd_demo)

    exp = commands.add_parser("export", help="write scenarios to CSV in the format of the stand")
    exp.add_argument("--scenario", choices=PROFILES, action="append", help="can be repeated; all by default")
    exp.add_argument("--seed", type=int, nargs="+", default=[101, 102, 103])
    exp.add_argument("--duration", type=float, default=400.0)
    exp.add_argument("--interval", type=float, default=5.0)
    exp.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parent / "data")
    exp.set_defaults(func=cmd_export)
    return parser.parse_args(argv)


if __name__ == "__main__":
    arguments = parse_args()
    sys.exit(arguments.func(arguments))
