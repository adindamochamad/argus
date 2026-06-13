"""Drift Detector — behavioral consistency monitor.

Subscribes to canary results in the Band room, maintains a rolling
drift score, and posts a DRIFT_ALERT with evidence when the score
breaches the threshold. Pure statistics, no LLM.
"""

from argus_band.message_types import Message, MessageType
from config.settings import DRIFT_ALERT_THRESHOLD
from core.drift_scorer import DriftScorer


class DriftDetector:
    name = "argus-drift"

    def __init__(self, bus, room: str, scorer: DriftScorer | None = None):
        self.bus = bus
        self.room = room
        self.scorer = scorer or DriftScorer()
        self.recent_failures: list[dict] = []
        self._alerted = False
        bus.subscribe(room, self.on_message)

    def on_message(self, room: str, message: Message) -> None:
        if message.type is not MessageType.CANARY_RESULT:
            return
        result = message.payload
        score = self.scorer.record(result["passed"])
        if not result["passed"]:
            self.recent_failures.append(result)
            self.recent_failures = self.recent_failures[-10:]
        # Strict > so a score exactly on the MEDIUM/HIGH boundary (35%)
        # doesn't fire an ambiguous alert; first breach lands clearly HIGH.
        if score > DRIFT_ALERT_THRESHOLD and not self._alerted:
            self._alerted = True  # one alert per breach episode
            self.bus.publish(self.room, Message(
                type=MessageType.DRIFT_ALERT,
                sender=self.name,
                payload={
                    "drift_score": score,
                    "threshold": DRIFT_ALERT_THRESHOLD,
                    "window_samples": self.scorer.sample_count,
                    "evidence": self.recent_failures[-5:],
                },
            ))

    def reset_alert(self) -> None:
        self._alerted = False
