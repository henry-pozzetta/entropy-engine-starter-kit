"""Where the viewer's numbers come from: the built-in demo, a CSV file, or a TCP stream."""
from __future__ import annotations

import csv
import json
import math
import queue
import random
import socket
import threading
import time


def to_number(token):
    """Return a finite float, or None. Accepts 1.5, "1.5" and {"value": 1.5}."""
    try:
        text = str(token).strip()
        if text.startswith("{"):
            text = json.loads(text)["value"]
        number = float(text)
    except (ValueError, KeyError, TypeError):
        return None
    return number if math.isfinite(number) else None


class DemoSource:
    """
    Random values between 0 and 100, for learning.

    Calm values stay close to 50. Busy values wander further. Wild values land
    anywhere. Only the spread changes, never the middle.
    """
    LIMITS = (0.0, 100.0)
    SPREAD = {"calm": 2.0, "busy": 10.0, "wild": 60.0}

    def __init__(self, mode="calm", seed=None):
        self.mode = mode
        self._random = random.Random(seed)

    def next(self):
        x = self._random.gauss(50.0, self.SPREAD[self.mode])
        # Fold values that pass an edge back inside, like a ball off a wall.
        x = abs(x) % 200.0
        return 200.0 - x if x > 100.0 else x


class CSVSource:
    """The 'value' column of a CSV file, or else its first column. Repeats at the end."""

    def __init__(self, path):
        with open(path, newline="", encoding="utf-8-sig") as f:
            rows = [row for row in csv.reader(f) if row]
        if not rows:
            raise ValueError(f"{path} is empty")
        header = [cell.strip().lower() for cell in rows[0]]
        column = header.index("value") if "value" in header else 0
        cells = [row[column] if column < len(row) else "" for row in rows]
        numbers = [to_number(cell) for cell in cells]
        if numbers[0] is None:          # a header line
            numbers = numbers[1:]
        self.values = [n for n in numbers if n is not None]
        self.skipped = len(numbers) - len(self.values)
        if not self.values:
            raise ValueError(f"{path} has no numbers in its first or 'value' column")
        self._i = 0

    def limits(self):
        low, high = min(self.values), max(self.values)
        return (low, high) if high > low else (low - 0.5, high + 0.5)

    def next(self):
        x = self.values[self._i % len(self.values)]
        self._i += 1
        return x


class TCPSource:
    """Lines from a TCP server such as test_stream_gen.py, handed over in the order they arrive."""

    def __init__(self, host, port):
        self.host, self.port = host, port
        self.connected = False
        self.skipped = 0
        self._queue = queue.Queue(maxsize=10_000)
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        while True:
            try:
                with socket.create_connection((self.host, self.port), timeout=5) as s:
                    s.settimeout(None)
                    self.connected = True
                    for line in s.makefile("r", encoding="utf-8", errors="replace"):
                        if line.strip():
                            self._queue.put(line)
            except OSError:
                pass
            self.connected = False
            time.sleep(0.5)

    def next(self, timeout=0.5):
        """The next number in order, or None if nothing usable arrived."""
        try:
            number = to_number(self._queue.get(timeout=timeout))
        except queue.Empty:
            return None
        if number is None:
            self.skipped += 1
        return number
