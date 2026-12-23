import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace

import lossy_proxy
from run_h3 import evaluate, percentile


class Api(BaseHTTPRequestHandler):
    hits = 0

    def log_message(self, *_):
        pass

    def do_GET(self):
        type(self).hits += 1
        data = json.dumps({"ok": True}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class ProxyTest(unittest.TestCase):
    def setUp(self):
        self._hold, lossy_proxy.HOLD_S = lossy_proxy.HOLD_S, 0.0
        Api.hits = 0
        self.api = ThreadingHTTPServer(("127.0.0.1", 0), Api)
        threading.Thread(target=self.api.serve_forever, daemon=True).start()

    def tearDown(self):
        lossy_proxy.HOLD_S = self._hold
        self.api.shutdown()
        self.api.server_close()

    def run_requests(self, loss, seed, count=60, outage=False):
        proxy = lossy_proxy.LossyProxy(f"http://127.0.0.1:{self.api.server_port}", loss, seed)
        proxy.set_outage(outage)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        outcome = []
        for _ in range(count):
            try:
                outcome.append(opener.open(proxy.url + "/health", timeout=2).status == 200)
            except (OSError, urllib.error.URLError):
                outcome.append(False)
        proxy.close()
        return outcome, proxy.stats

    def test_same_seed_loses_the_same_exchanges(self):
        self.assertEqual(self.run_requests(0.3, "a"), self.run_requests(0.3, "a"))
        self.assertNotEqual(self.run_requests(0.3, "a")[0], self.run_requests(0.3, "b")[0])

    def test_lost_response_reaches_the_api(self):
        outcome, stats = self.run_requests(0.5, "c")
        self.assertGreater(stats["lost_responses"], 0)
        self.assertGreater(stats["lost_requests"], 0)
        self.assertEqual(Api.hits, stats["forwarded"] + stats["lost_responses"])
        self.assertEqual(sum(outcome), stats["forwarded"])

    def test_outage_blocks_everything(self):
        outcome, _ = self.run_requests(0.0, "d", count=5, outage=True)
        self.assertEqual((sum(outcome), Api.hits), (0, 0))


class EvaluationTest(unittest.TestCase):
    def test_counts_missing_and_duplicate_rows(self):
        run = {
            "loss_pct": 30, "outage_s": 0, "mode": "buffer", "repeat": 1, "device_id": "d", "session_id": "s",
            "packets": [SimpleNamespace(seq=i, result="stored") for i in range(1, 5)],
            "recovery_s": None, "proxy": {"lost_requests": 0, "lost_responses": 0},
        }
        rows = [{"session_id": "s", "seq": str(n), "delay_s": "1.0"} for n in (1, 2, 2, 9)]
        result = evaluate(run, rows)
        self.assertEqual((result["stored_unique"], result["delivery_pct"]), (2, 50.0))
        self.assertEqual((result["duplicates_in_db"], result["unexpected"]), (1, 1))

    def test_percentile(self):
        self.assertEqual(percentile(list(range(1, 101)), 0.95), 95)
        self.assertEqual(percentile([7], 0.95), 7)


if __name__ == "__main__":
    unittest.main()
