"""HTTP proxy that loses requests and responses with a fixed seed.

A lost request never reaches the API. A lost response is worse: the API has stored the
packet, but the device does not know it and sends it again. That case tests deduplication.
"""

import http.client
import random
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

HOLD_S = 5.0  # longer than the client timeout of 3 s, like a packet lost on the air


class LossyProxy:
    def __init__(self, target_url: str, loss: float, seed: str):
        """loss is the probability that one exchange fails; half of the failures hit the response."""
        self.stats = {"forwarded": 0, "lost_requests": 0, "lost_responses": 0, "refused_in_outage": 0}
        self._target = urlsplit(target_url).netloc
        self._loss = loss
        self._rng = random.Random(seed)
        self._lock = threading.Lock()
        self._outage = False
        proxy = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                self._forward(None)

            def do_POST(self):
                self._forward(self.rfile.read(int(self.headers.get("Content-Length", 0))))

            def _forward(self, body):
                fate = proxy._fate()
                if fate in ("lost_requests", "refused_in_outage"):
                    time.sleep(HOLD_S)
                    self.close_connection = True
                    return
                headers = {k: v for k, v in self.headers.items() if k.lower() in ("content-type", "x-api-key")}
                upstream = http.client.HTTPConnection(proxy._target, timeout=10)
                try:
                    upstream.request(self.command, self.path, body, headers)
                    response = upstream.getresponse()
                    data = response.read()
                finally:
                    upstream.close()
                if fate == "lost_responses":
                    time.sleep(HOLD_S)
                    self.close_connection = True
                    return
                try:
                    self.send_response(response.status)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                except OSError:
                    pass  # the client has gone

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        self._server.block_on_close = False
        self.url = f"http://127.0.0.1:{self._server.server_port}"
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    def set_outage(self, active: bool) -> None:
        with self._lock:
            self._outage = active

    def _fate(self) -> str:
        with self._lock:
            if self._outage:
                fate = "refused_in_outage"
            else:
                draw = self._rng.random()
                fate = "lost_requests" if draw < self._loss / 2 else "lost_responses" if draw < self._loss else "forwarded"
            self.stats[fate] += 1
            return fate

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()
