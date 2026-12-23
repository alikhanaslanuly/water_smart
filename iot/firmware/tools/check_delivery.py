#!/usr/bin/env python3
"""Delivery check (DIP-20, DIP-25): is every generated (session_id, seq) stored exactly once?

host   runs the device logic of the firmware on this computer (host/host_device.cpp) with a
       simulated sensor, switches its network off and on, then compares with the API history.
board  checks a real ESP32 after the outage was made by hand. Python 3.9+, no packages.
"""

import argparse
import json
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def history(api_url: str, device_id: str) -> list:
    query = urllib.parse.urlencode({"device_id": device_id, "limit": 5000})
    with _opener.open(f"{api_url}/api/v1/measurements?{query}", timeout=10) as response:
        return json.load(response)["items"]


def reconcile(items: list, session_id: str, last_seq: int) -> dict:
    """Compare the stored records of one session with the generated numbers 1..last_seq."""
    stored = Counter(i["seq"] for i in items if i["session_id"] == session_id)
    generated = set(range(1, last_seq + 1))
    delivered = len(generated & set(stored))
    return {
        "generated": last_seq,
        "stored_unique": delivered,
        "missing": sorted(generated - set(stored)),
        "unexpected": sorted(set(stored) - generated),
        "duplicates_in_db": sum(n - 1 for n in stored.values()),
        "delivery_pct": round(100 * delivered / last_seq, 2) if last_seq else 0.0,
    }


def passed(result: dict) -> bool:
    return result["generated"] > 0 and not (result["missing"] or result["unexpected"] or result["duplicates_in_db"])


def run_host(args: argparse.Namespace, repeat: int) -> dict:
    url = urllib.parse.urlsplit(args.api_url)
    device_id = f"host-{args.batch}-r{repeat}"
    process = subprocess.Popen(
        [str(args.binary), url.hostname, str(url.port or 80), args.api_key, device_id, str(args.interval_ms)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
    )

    def command(text: str) -> None:
        process.stdin.write(text + "\n")
        process.stdin.flush()

    time.sleep(args.before)
    if args.outage:
        command("wifi off")
        time.sleep(args.outage)
        command("wifi on")
    time.sleep(args.after)
    output, _ = process.communicate("stop\n", timeout=90)
    lines = output.splitlines()
    session = next(line.split()[1] for line in lines if line.startswith("session "))
    last_seq = max(int(line.split()[1]) for line in lines if line.startswith("generated "))
    return {"repeat": repeat, "device_id": device_id, "session_id": session,
            **reconcile(history(args.api_url, device_id), session, last_seq), "device_log": lines[-1]}


def cmd_host(args: argparse.Namespace) -> int:
    args.batch = datetime.now(timezone.utc).strftime("%m%d%H%M%S")
    print(f"SIMULATION on this computer, outage {args.outage} s, repeats {args.repeats}")
    with ThreadPoolExecutor(args.repeats) as pool:
        results = list(pool.map(lambda r: run_host(args, r), range(1, args.repeats + 1)))
    for r in results:
        print(json.dumps(r))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps({
            "source": "simulation: firmware logic on a computer, not an ESP32",
            "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "interval_ms": args.interval_ms, "outage_s": args.outage, "before_s": args.before, "after_s": args.after,
            "runs": results,
        }, indent=2) + "\n", encoding="utf-8")
    ok = all(passed(r) for r in results)
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


def cmd_board(args: argparse.Namespace) -> int:
    # The board keeps measuring, so newer readings than last_seq are normal.
    items = [i for i in history(args.api_url, args.device_id) if i["seq"] <= args.last_seq]
    result = reconcile(items, args.session, args.last_seq)
    print(json.dumps(result, indent=2))
    print("PASS" if passed(result) else "FAIL")
    return 0 if passed(result) else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--api-url", default="http://localhost:8080")
    commands = parser.add_subparsers(dest="command", required=True)

    host = commands.add_parser("host", help="firmware logic on this computer, simulated sensor")
    host.add_argument("--binary", type=Path, required=True, help="compiled host/host_device.cpp")
    host.add_argument("--api-key", default="change-me-device-key")
    host.add_argument("--outage", type=float, default=120, help="seconds without the network")
    host.add_argument("--before", type=float, default=30)
    host.add_argument("--after", type=float, default=30)
    host.add_argument("--interval-ms", type=int, default=5000)
    host.add_argument("--repeats", type=int, default=3)
    host.add_argument("--out", type=Path, help="save the result as JSON")
    host.set_defaults(func=cmd_host)

    board = commands.add_parser("board", help="real ESP32; session and last seq are in the serial monitor")
    board.add_argument("--device-id", default="esp32-001")
    board.add_argument("--session", required=True)
    board.add_argument("--last-seq", type=int, required=True, help="last seq printed before checking")
    board.set_defaults(func=cmd_board)

    args = parser.parse_args()
    args.api_url = args.api_url.rstrip("/")
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
