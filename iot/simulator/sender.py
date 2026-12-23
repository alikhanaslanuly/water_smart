"""Delivery of readings with the same rules as the firmware (D-02, D-06, D-10, D-11)."""

import json
import random
import threading
import time
import urllib.error
import urllib.request
import uuid
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from http.client import HTTPException
from typing import Callable, List, Optional

from scenarios import Reading

TIMEOUT_S = 3.0
BACKOFF_MIN_S = 1.0
BACKOFF_MAX_S = 30.0
BUFFER_CAPACITY = 720

# Local network only: ignore proxy settings of the operating system.
_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


@dataclass
class Packet:
    seq: int
    reading: Reading
    measured_mono: float
    attempts: int = 0
    result: str = "pending"  # pending, stored, duplicate, rejected, lost
    done_mono: Optional[float] = None


def backoff(failures: int, rng: random.Random) -> float:
    """1, 2, 4 ... 30 s with random jitter, always within 1 to 30 s."""
    ceiling = min(BACKOFF_MAX_S, BACKOFF_MIN_S * 2 ** min(failures, 10))
    return max(BACKOFF_MIN_S, ceiling * rng.uniform(0.5, 1.0))


class Sender:
    """Keeps readings in a bounded buffer and sends them oldest first from its own thread.

    With buffered=False every reading gets one attempt and is lost if it fails.
    """

    def __init__(
        self,
        base_url: str,
        api_key: str,
        device_id: str,
        buffered: bool = True,
        log: Callable[[str], None] = lambda _: None,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.device_id = device_id
        self.session_id = uuid.uuid4().hex[:8]
        self.buffered = buffered
        self.packets: List[Packet] = []
        self.unauthorized = False
        self._log = log
        self._capacity = BUFFER_CAPACITY if buffered else 1
        self._buffer: deque = deque()
        self._cond = threading.Condition()
        self._clock_offset: Optional[float] = None
        self._network_up = True
        self._stopping = False
        self._rng = random.Random()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> "Sender":
        self._thread.start()
        return self

    def add(self, reading: Reading) -> Packet:
        """Queue a reading taken now. Only uptime is known here; UTC is added before sending."""
        with self._cond:
            packet = Packet(len(self.packets) + 1, reading, time.monotonic())
            self.packets.append(packet)
            if len(self._buffer) >= self._capacity:
                self._finish(self._buffer.popleft(), "lost")
            self._buffer.append(packet)
            self._cond.notify_all()
            return packet

    def set_network(self, up: bool) -> None:
        """Simulated Wi-Fi switch. Reconnection wakes the sender at once."""
        with self._cond:
            self._network_up = up
            self._cond.notify_all()

    def pending(self) -> int:
        with self._cond:
            return len(self._buffer)

    def flush(self, timeout_s: float) -> bool:
        """Wait until the buffer is empty. Returns False on timeout or a rejected key."""
        deadline = time.monotonic() + timeout_s
        while self.pending() and not self.unauthorized and time.monotonic() < deadline:
            time.sleep(0.05)
        return self.pending() == 0

    def stop(self) -> None:
        with self._cond:
            self._stopping = True
            self._cond.notify_all()
        self._thread.join(TIMEOUT_S * 3)

    def lost(self) -> int:
        return sum(p.result == "lost" for p in self.packets)

    def _finish(self, packet: Packet, result: str) -> None:
        packet.result = result
        packet.done_mono = time.monotonic()

    def _run(self) -> None:
        failures = 0
        while True:
            with self._cond:
                self._cond.wait_for(lambda: self._stopping or (self._buffer and self._network_up))
                if self._stopping:
                    return
                packet = self._buffer[0]
            result = self._attempt(packet)
            if result == "unauthorized":
                self.unauthorized = True
                self._log("API key was rejected (401): sending stopped, buffer kept")
                return
            with self._cond:
                if result is None and self.buffered:
                    failures += 1
                    delay = backoff(failures - 1, self._rng)
                    self._log(f"seq {packet.seq}: no answer, {len(self._buffer)} in buffer, retry in {delay:.1f} s")
                    was_up = self._network_up
                    self._cond.wait_for(lambda: self._stopping or self._network_up != was_up, delay)
                    continue
                failures = 0
                if self._buffer and self._buffer[0] is packet:
                    self._buffer.popleft()
                    self._finish(packet, result or "lost")

    def _attempt(self, packet: Packet) -> Optional[str]:
        """Send once. None means that a retry is needed."""
        packet.attempts += 1
        try:
            if self._clock_offset is None:
                self._sync_clock()
            body = self._body(packet)
            request = urllib.request.Request(
                f"{self.base_url}/api/v1/measurements",
                data=json.dumps(body).encode(),
                headers={"Content-Type": "application/json", "X-API-Key": self.api_key},
            )
            with _opener.open(request, timeout=TIMEOUT_S) as response:
                answer = json.load(response)
            result = "duplicate" if answer["duplicate"] else "stored"
            self._log(f"seq {packet.seq}: level {packet.reading.level_cm} cm -> {result}, state {answer['state']}")
            return result
        except urllib.error.HTTPError as error:
            if error.code == 401:
                return "unauthorized"
            if error.code == 400:
                self._log(f"seq {packet.seq}: rejected, skipped: {error.read().decode(errors='replace')}")
                return "rejected"
            return None
        except (OSError, HTTPException, ValueError, KeyError) as error:
            # HTTPException and ValueError cover a response that was cut off.
            self._log(f"seq {packet.seq}: {type(error).__name__}")
            return None

    def _sync_clock(self) -> None:
        """Take UTC from the server (D-06): the offset is applied to uptime."""
        before = time.monotonic()
        with _opener.open(f"{self.base_url}/health", timeout=TIMEOUT_S) as response:
            server_time = json.load(response)["server_time"]
        middle = (before + time.monotonic()) / 2
        self._clock_offset = datetime.fromisoformat(server_time.replace("Z", "+00:00")).timestamp() - middle

    def _body(self, packet: Packet) -> dict:
        reading = packet.reading
        measured = datetime.fromtimestamp(self._clock_offset + packet.measured_mono, timezone.utc)
        body = {
            "device_id": self.device_id,
            "session_id": self.session_id,
            "seq": packet.seq,
            "sensor_ok": reading.sensor_ok,
            "measured_at": measured.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        }
        if reading.sensor_ok:
            body["water_level_cm"] = reading.level_cm
            body["raw_level_cm"] = reading.raw_level_cm
        return body
