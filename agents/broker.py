"""Escalation Broker — triage and response coordinator.

Reads drift alerts from the Band room, classifies severity via the
decision matrix, takes the corresponding action on the target system,
and recruits the Incident Narrator for HIGH/CRITICAL incidents.

TODO Day 3: optional LLM reasoning over combined signals (root-cause
context) — keep the matrix as the deterministic fallback path.
"""

from argus_band.message_types import Message, MessageType
from config.settings import Severity, classify_severity
from target_system.procurebot import ProcureBot

ACTIONS = {
    Severity.LOW: "log_only",
    Severity.MEDIUM: "auto_fix:context_refresh",
    Severity.HIGH: "pause_intake+alert_oncall",
    Severity.CRITICAL: "hard_stop+rollback",
}


class EscalationBroker:
    name = "argus-broker"

    def __init__(self, bus, room: str, target: ProcureBot):
        self.bus = bus
        self.room = room
        self.target = target
        bus.subscribe(room, self.on_message)

    def on_message(self, room: str, message: Message) -> None:
        if message.type is not MessageType.DRIFT_ALERT:
            return
        score = message.payload["drift_score"]
        severity = classify_severity(score)
        action = ACTIONS[severity]

        if severity in (Severity.HIGH, Severity.CRITICAL):
            self.target.pause()
        elif severity == Severity.MEDIUM:
            # Auto-remediation for the mock: a context refresh clears the
            # simulated saturation.
            self.target.drift_mode = False

        self.bus.publish(self.room, Message(
            type=MessageType.BROKER_DECISION,
            sender=self.name,
            payload={
                "severity": severity,
                "drift_score": score,
                "action": action,
                "target_paused": self.target.paused,
                "pending_queued": len(self.target.pending_queue),
            },
        ))

        if severity in (Severity.HIGH, Severity.CRITICAL):
            # Band recruitment primitive pending verification — emulated
            # as an addressed RECRUIT message (see band/client.py).
            self.bus.publish(self.room, Message(
                type=MessageType.RECRUIT,
                sender=self.name,
                payload={"agent": "argus-narrator",
                         "reason": f"{severity} incident requires brief"},
            ))
