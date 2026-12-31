"""
Entropy Engine streaming core
-----------------------------
Shannon entropy of the most recent values, with smoothing and the first two
rates of change. The caller drives the timing; nothing here sleeps.

Values are sorted into equal bins between a low and a high limit that stay
FIXED while running. That matters: if the bins stretched to fit the data, calm
and wild data would fill them equally and give the same reading.
"""
from __future__ import annotations

import collections
import math
from typing import Dict, Iterable, Iterator

import numpy as np


class EntropyStream:
    """
    Feed values one at a time with update().

    - bins:   number of equal bins between low and high
    - window: how many recent values to keep
    - dt:     seconds between values, used only for the rates of change
    - ema:    smoothing of the reading, in (0, 1]; lower is smoother

    The reading H is entropy divided by its highest possible value for this many
    bins, so 0 means every value landed in one bin, and 1 means the values are
    spread evenly over all of them.
    """

    def __init__(self, *, low: float = 0.0, high: float = 1.0, bins: int = 32,
                 window: int = 256, dt: float = 0.05, ema: float = 0.20):
        if bins < 2:
            raise ValueError("bins must be 2 or more")
        if window < 2:
            raise ValueError("window must be 2 or more")
        if dt <= 0:
            raise ValueError("dt must be greater than 0")
        if not 0.0 < ema <= 1.0:
            raise ValueError("ema must be greater than 0 and at most 1")
        if not high > low:
            raise ValueError("high must be greater than low")
        self.low, self.high = float(low), float(high)
        self.bins, self.window, self.dt, self.ema = int(bins), int(window), float(dt), float(ema)
        self.counts = np.zeros(self.bins, dtype=np.int64)  # values in each bin
        self._recent = collections.deque()                 # (bin, was it outside?)
        self.outside = 0                                   # recent values beyond the limits
        self.seen = 0
        self.H = None
        self.Y = 0.0
        self.Z = 0.0

    def update(self, x: float) -> Dict[str, float]:
        outside = not self.low <= x <= self.high
        x = min(self.high, max(self.low, x))
        b = min(self.bins - 1, int((x - self.low) / (self.high - self.low) * self.bins))

        if len(self._recent) == self.window:
            old_bin, old_outside = self._recent.popleft()
            self.counts[old_bin] -= 1
            self.outside -= old_outside
        self._recent.append((b, outside))
        self.counts[b] += 1
        self.outside += outside
        self.seen += 1

        p = self.counts[self.counts > 0] / len(self._recent)
        raw = float(-(p * np.log(p)).sum() / math.log(self.bins))
        raw = min(1.0, max(0.0, raw))

        if self.H is None:
            self.H = raw
        else:
            previous_H, previous_Y = self.H, self.Y
            self.H = self.ema * raw + (1.0 - self.ema) * previous_H
            self.Y = (self.H - previous_H) / self.dt
            self.Z = (self.Y - previous_Y) / self.dt
        return {"t": self.seen * self.dt, "H": self.H, "Y": self.Y, "Z": self.Z}

    @property
    def filled(self) -> float:
        """How full the window is, from 0 to 1."""
        return len(self._recent) / self.window

    @property
    def outside_share(self) -> float:
        """Share of recent values beyond the limits, from 0 to 1."""
        return self.outside / len(self._recent) if self._recent else 0.0


def stream_entropy(
    sample_iter: Iterable[float],
    *,
    bins: int = 32,
    window: int = 256,
    dt: float = 0.05,
    ema: float = 0.20,
) -> Iterator[Dict[str, float]]:
    """Yield {"t", "H", "Y", "Z"} for each value. Values must already be scaled to 0..1."""
    engine = EntropyStream(bins=bins, window=window, dt=dt, ema=ema)
    for x in sample_iter:
        yield engine.update(x)
