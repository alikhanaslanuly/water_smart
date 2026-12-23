import json
import random
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import sender as sender_module
from scenarios import PROFILES, Reading, generate
from sender import BUFFER_CAPACITY, Sender, backoff
from simulate import CSV_COLUMNS, export


class FakeApi:
    """Small stand-in for the API with a scripted list of answers."""

    def __init__(self, answers=()):
        self.answers = list(answers)
        self.received = []
        api = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def reply(self, code, body):
                data = json.dumps(body).encode()
                self.send_response(code)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                self.reply(200, {"status": "ok", "server_time": "2026-12-24T10:00:00.250Z"})

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                action = api.answers.pop(0) if api.answers else 201
                if action == "lose response":
                    api.received.append(body)
                    self.connection.close()
                    return
                if action in (200, 201):
                    duplicate = any(b["seq"] == body["seq"] for b in api.received)
                    api.received.append(body)
                    self.reply(200 if duplicate else 201, {"duplicate": duplicate, "state": "NORMAL"})
                else:
                    self.reply(action, {"error": {}})

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


GOOD = Reading(0.0, 12.1, 12.0, True)


class ScenarioTest(unittest.TestCase):
    def test_same_seed_gives_same_series(self):
        for name in PROFILES:
            with self.subTest(name):
                self.assertEqual(list(generate(name, 7)), list(generate(name, 7)))
                self.assertNotEqual(list(generate(name, 7)), list(generate(name, 8)))

    def test_levels_stay_in_vessel(self):
        for name in PROFILES:
            for seed in range(20):
                for r in generate(name, seed):
                    if r.sensor_ok:
                        self.assertTrue(0 <= r.level_cm <= 25 and 0 <= r.raw_level_cm <= 25)
                    else:
                        self.assertIsNone(r.level_cm)

    def test_scenarios_do_what_they_say(self):
        for seed in range(20):
            peak = lambda name: max(r.level_cm for r in generate(name, seed) if r.sensor_ok)
            self.assertLess(peak("normal"), 15)
            self.assertGreaterEqual(peak("rising"), 20)
            self.assertGreaterEqual(peak("rapid_rise"), 20)
            drain = list(generate("drain", seed))
            self.assertGreater(drain[0].level_cm, 20)
            self.assertLess(drain[-1].level_cm, 14)
            self.assertLess(len(list(generate("dropout", seed))), 80)
            self.assertTrue(any(not r.sensor_ok for r in generate("sensor_fault", seed)))

    def test_rainstorm_gives_both_outcomes(self):
        peaks = [max(r.level_cm for r in generate("rainstorm", seed)) for seed in range(40)]
        self.assertTrue(any(p >= 20 for p in peaks) and any(p < 20 for p in peaks))

    def test_export_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "run.csv"
            self.assertEqual(export("sensor_fault", 1, path, 400, 5), 80)
            lines = path.read_text().splitlines()
            self.assertEqual(lines[0], ",".join(CSV_COLUMNS))
            _, t_ms, distance, level, ok = lines[1].split(",")
            self.assertEqual((t_ms, ok), ("0", "true"))
            self.assertAlmostEqual(float(distance) + float(level), 35.0)
            self.assertTrue(any(line.endswith(",,,false") for line in lines))


class SenderTest(unittest.TestCase):
    def setUp(self):
        self._saved = sender_module.BACKOFF_MIN_S, sender_module.BACKOFF_MAX_S
        sender_module.BACKOFF_MIN_S = sender_module.BACKOFF_MAX_S = 0.01

    def tearDown(self):
        sender_module.BACKOFF_MIN_S, sender_module.BACKOFF_MAX_S = self._saved

    def deliver(self, answers, count=3, **options):
        api = FakeApi(answers)
        self.addCleanup(api.close)
        s = Sender(api.url, "key", "dev", **options).start()
        self.addCleanup(s.stop)
        for _ in range(count):
            s.add(GOOD)
            if not s.buffered:
                s.flush(5)
        s.flush(5)
        return api, s

    def test_retries_until_delivered_in_order(self):
        api, s = self.deliver([500, 503, 429])
        self.assertEqual([b["seq"] for b in api.received], [1, 2, 3])
        self.assertEqual(s.packets[0].attempts, 4)

    def test_lost_response_is_repeated_with_identical_body(self):
        api, s = self.deliver(["lose response"], count=1)
        self.assertEqual(len(api.received), 2)
        self.assertEqual(api.received[0], api.received[1])
        self.assertEqual(s.packets[0].result, "duplicate")

    def test_bad_request_is_skipped(self):
        api, s = self.deliver([400])
        self.assertEqual([b["seq"] for b in api.received], [2, 3])
        self.assertEqual(s.packets[0].result, "rejected")

    def test_unauthorized_stops_and_keeps_buffer(self):
        api, s = self.deliver([401])
        self.assertTrue(s.unauthorized)
        self.assertEqual((s.pending(), api.received), (3, []))

    def test_without_buffer_one_attempt(self):
        api, s = self.deliver([500], buffered=False)
        self.assertEqual([b["seq"] for b in api.received], [2, 3])
        self.assertEqual((s.packets[0].attempts, s.lost()), (1, 1))

    def test_wifi_outage_is_buffered(self):
        api, s = self.deliver([], count=1)
        s.set_network(False)
        for _ in range(5):
            s.add(GOOD)
        time.sleep(0.1)
        self.assertEqual(s.pending(), 5)
        s.set_network(True)
        self.assertTrue(s.flush(5))
        self.assertEqual([b["seq"] for b in api.received], [1, 2, 3, 4, 5, 6])

    def test_overflow_drops_oldest_and_counts(self):
        s = Sender("http://127.0.0.1:1", "key", "dev")
        for _ in range(BUFFER_CAPACITY + 5):
            s.add(GOOD)
        self.assertEqual((s.pending(), s.lost()), (BUFFER_CAPACITY, 5))
        self.assertEqual(s.packets[4].result, "lost")
        self.assertEqual(s.packets[5].result, "pending")


class BackoffTest(unittest.TestCase):
    def test_range(self):
        rng = random.Random(1)
        for failures in range(50):
            self.assertTrue(1.0 <= backoff(failures, rng) <= 30.0)
        self.assertGreater(max(backoff(9, rng) for _ in range(100)), 25)


if __name__ == "__main__":
    unittest.main()
