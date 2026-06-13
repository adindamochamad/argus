"""Rolling-window drift scoring over canary results.

Score = % of failed canaries in the window. seed() lets the demo start
from a realistic healthy history so a breach reflects accumulated
evidence, not a single sample.
"""

from collections import deque

from config.settings import ROLLING_WINDOW_SIZE


class DriftScorer:
    def __init__(self, window_size: int = ROLLING_WINDOW_SIZE):
        self._window: deque[bool] = deque(maxlen=window_size)

    def record(self, passed: bool) -> float:
        self._window.append(passed)
        return self.score

    def seed(self, passes: int) -> None:
        for _ in range(passes):
            self._window.append(True)

    @property
    def score(self) -> float:
        if not self._window:
            return 0.0
        failed = sum(1 for p in self._window if not p)
        return round(100.0 * failed / len(self._window), 1)

    @property
    def sample_count(self) -> int:
        return len(self._window)
