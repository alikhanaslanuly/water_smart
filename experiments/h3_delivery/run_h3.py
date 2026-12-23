#!/usr/bin/env python3
"""H3 (committee): does the buffer keep the data during packet loss and outages?

Every run is a separate simulated device with its own proxy, so all runs go in parallel.
The list of generated packets is compared with the rows in PostgreSQL. Python 3.9+, no packages.
"""

import argparse
import csv
import json
import math
import os
import shlex
import statistics
import subprocess
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "iot" / "simulator"))

from lossy_proxy import LossyProxy  # noqa: E402
from scenarios import generate  # noqa: E402
from sender import Sender  # noqa: E402

DEFAULT_PSQL = "docker compose exec -T db psql -U drainage -d drainage"


def query(psql: str, sql: str) -> list:
    """Run a query through psql and return rows as dictionaries."""
    command = shlex.split(psql) + ["-X", "-v", "ON_ERROR_STOP=1", "--csv", "-c", sql]
    done = subprocess.run(command, capture_output=True, text=True, cwd=HERE.parents[1])
    if done.returncode != 0:
        raise SystemExit(f"psql failed: {done.stderr.strip()}\nCheck --psql, now: {psql}")
    return list(csv.DictReader(done.stdout.splitlines()))


def conditions(args) -> list:
    """Loss without an outage, then every outage without loss; each with and without the buffer."""
    network = [(loss, 0) for loss in args.loss] + [(0, outage) for outage in args.outage if outage]
    return [
        {"loss_pct": loss, "outage_s": outage, "mode": mode, "repeat": repeat}
        for loss, outage in network
        for mode in ("buffer", "no_buffer")
        for repeat in range(1, args.repeats + 1)
    ]


def run_one(condition: dict, args, batch: str) -> dict:
    c = condition
    name = f"h3-{batch}-l{c['loss_pct']}-o{c['outage_s']}-{'b' if c['mode'] == 'buffer' else 'n'}-r{c['repeat']}"
    # Both modes of a repeat use the same seed.
    seed = f"{args.seed}:{c['loss_pct']}:{c['outage_s']}:{c['repeat']}"
    proxy = LossyProxy(args.api_url, c["loss_pct"] / 100, seed)
    sender = Sender(proxy.url, args.api_key, name, buffered=c["mode"] == "buffer").start()
    outage_end = {}

    def outage() -> None:
        time.sleep(args.outage_at)
        proxy.set_outage(True)
        time.sleep(c["outage_s"])
        proxy.set_outage(False)
        outage_end["mono"] = time.monotonic()

    if c["outage_s"]:
        threading.Thread(target=outage, daemon=True).start()
    start = time.monotonic()
    for reading in generate("normal", c["repeat"], args.duration, args.interval):
        time.sleep(max(0.0, start + reading.t_s - time.monotonic()))
        sender.add(reading)
    time.sleep(max(0.0, start + args.duration - time.monotonic()))
    sender.flush(args.grace)
    unsent = sender.pending()
    sender.stop()
    time.sleep(0.5)
    proxy.close()
    if sender.unauthorized:
        raise SystemExit("API rejected the device key, set DEVICE_API_KEY")

    recovery = None
    if outage_end and c["mode"] == "buffer" and not unsent:
        backlog = [p.done_mono for p in sender.packets if p.measured_mono <= outage_end["mono"]]
        recovery = round(max(0.0, max(backlog) - outage_end["mono"]), 1)
    return {**c, "device_id": name, "session_id": sender.session_id, "packets": sender.packets,
            "unsent": unsent, "recovery_s": recovery, "proxy": dict(proxy.stats)}


def percentile(values: list, share: float) -> float:
    """Nearest-rank percentile: the smallest value that covers the given share."""
    return sorted(values)[max(0, math.ceil(share * len(values)) - 1)]


def evaluate(run: dict, rows: list) -> dict:
    """Compare generated (session_id, seq) pairs with the database."""
    sent = {(run["session_id"], p.seq) for p in run["packets"]}
    stored = [(r["session_id"], int(r["seq"])) for r in rows]
    delays = [float(r["delay_s"]) for r in rows]
    return {
        "loss_pct": run["loss_pct"], "outage_s": run["outage_s"], "mode": run["mode"], "repeat": run["repeat"],
        "device_id": run["device_id"],
        "generated": len(sent),
        "stored_unique": len(sent & set(stored)),
        "unexpected": len(set(stored) - sent),
        "delivery_pct": round(100 * len(sent & set(stored)) / len(sent), 2),
        "duplicates_in_db": len(stored) - len(set(stored)),
        "repeats_absorbed": sum(p.result == "duplicate" for p in run["packets"]),
        "lost_requests": run["proxy"]["lost_requests"],
        "lost_responses": run["proxy"]["lost_responses"],
        "delay_median_s": round(statistics.median(delays), 3) if delays else None,
        "delay_p95_s": round(percentile(delays, 0.95), 3) if delays else None,
        "delay_max_s": round(max(delays), 3) if delays else None,
        "recovery_s": run["recovery_s"],
    }


def summary_table(results: list, rows_by_device: dict) -> list:
    groups = {}
    for r in results:
        groups.setdefault((r["loss_pct"], r["outage_s"], r["mode"]), []).append(r)
    lines = [
        "| Loss, % | Outage, s | Mode | Runs | Generated | Stored | Delivery, % (min of runs) | Duplicates in DB | Repeats absorbed | Delay median / p95 / max, s | Recovery max, s |",
        "| ---: | ---: | --- | ---: | ---: | ---: | --- | ---: | ---: | --- | ---: |",
    ]
    for (loss, outage, mode), g in groups.items():
        delays = [float(row["delay_s"]) for r in g for row in rows_by_device.get(r["device_id"], [])]
        generated, stored = sum(r["generated"] for r in g), sum(r["stored_unique"] for r in g)
        recovery = [r["recovery_s"] for r in g if r["recovery_s"] is not None]
        delay = f"{statistics.median(delays):.2f} / {percentile(delays, 0.95):.2f} / {max(delays):.2f}" if delays else "no data"
        lines.append(
            f"| {loss} | {outage} | {mode} | {len(g)} | {generated} | {stored} | {100 * stored / generated:.1f} "
            f"({min(r['delivery_pct'] for r in g):.1f}) | {sum(r['duplicates_in_db'] for r in g)} | "
            f"{sum(r['repeats_absorbed'] for r in g)} | {delay} | {max(recovery) if recovery else 'n/a'} |"
        )
    return lines


def write_csv(path: Path, rows: list) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--loss", type=int, nargs="+", default=[0, 30], help="percent of failed exchanges")
    parser.add_argument("--outage", type=int, nargs="*", default=[120], help="outage lengths, s")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--duration", type=float, default=480, help="length of a run, s")
    parser.add_argument("--interval", type=float, default=5)
    parser.add_argument("--outage-at", type=float, default=120, help="start of the outage, s")
    parser.add_argument("--grace", type=float, default=120, help="time to empty the buffer after the run, s")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--api-url", default=os.environ.get("SIM_API_URL", "http://localhost:8080"))
    parser.add_argument("--api-key", default=os.environ.get("DEVICE_API_KEY", "change-me-device-key"))
    parser.add_argument("--psql", default=DEFAULT_PSQL, help="command that opens psql on the API database")
    parser.add_argument("--out", type=Path, default=HERE / "results" / "pilot")
    args = parser.parse_args()
    if args.outage and args.outage_at + max(args.outage) >= args.duration:
        parser.error("--duration must be longer than --outage-at plus the longest outage")

    query(args.psql, "SELECT 1")
    batch = uuid.uuid4().hex[:6]
    plan = conditions(args)
    started = datetime.now(timezone.utc)
    print(f"{len(plan)} parallel runs of {args.duration:.0f} s, device prefix h3-{batch}- (simulation)", flush=True)
    with ThreadPoolExecutor(max_workers=len(plan)) as pool:
        runs = list(pool.map(lambda c: run_one(c, args, batch), plan))

    stored = query(args.psql, f"""
        SELECT device_id, session_id, seq, valid, measured_at, received_at,
               round(extract(epoch FROM received_at - measured_at)::numeric, 3) AS delay_s
        FROM measurements WHERE device_id LIKE 'h3-{batch}-%' ORDER BY device_id, seq""")
    by_device = {}
    for row in stored:
        by_device.setdefault(row["device_id"], []).append(row)
    results = [evaluate(run, by_device.get(run["device_id"], [])) for run in runs]

    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / "runs.csv", results)
    write_csv(args.out / "stored_in_db.csv", stored)
    write_csv(args.out / "sent_packets.csv", [
        {"device_id": r["device_id"], "session_id": r["session_id"], "seq": p.seq, "attempts": p.attempts, "result": p.result}
        for r in runs for p in r["packets"]
    ])
    settings = {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items() if k not in ("api_key", "psql", "out")}
    (args.out / "config.json").write_text(json.dumps({"started_at": started.isoformat(timespec="seconds"), "batch": batch, **settings}, indent=2) + "\n")
    text = [
        "# H3 (committee): delivery during loss and outages (simulation)", "",
        f"Started {started:%Y-%m-%d %H:%M} UTC. Simulated devices, interval {args.interval:g} s, runs of {args.duration:.0f} s, "
        f"seed {args.seed}. Loss is the share of failed exchanges, half of them lose the response after the API has stored the packet.",
        "", *summary_table(results, by_device), "",
        "Delay is `received_at - measured_at`; it includes the time in the buffer. It does not include the interface.",
        "Values slightly below zero are the error of the clock synchronisation at the start of a run (tens of milliseconds).",
        "Without the buffer half of the failed exchanges still deliver the packet, because only the response is lost.",
        "Repeats absorbed: packets whose last answer was `duplicate: true`.",
        "Recovery: time from the end of the outage until all packets measured before it ended are delivered.", "",
        "Raw data: `sent_packets.csv`, `stored_in_db.csv`, `runs.csv`, `config.json`.", "",
    ]
    (args.out / "summary.md").write_text("\n".join(text), encoding="utf-8")
    print("\n".join(text))
    return 0


if __name__ == "__main__":
    sys.exit(main())
