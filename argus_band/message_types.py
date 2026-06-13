"""Typed message schema for everything posted to a Band room."""

import json
import time
from dataclasses import dataclass, field
from enum import Enum


class MessageType(str, Enum):
    CANARY_RESULT = "canary_result"
    DRIFT_ALERT = "drift_alert"
    BROKER_DECISION = "broker_decision"
    RECRUIT = "recruit"
    INCIDENT_BRIEF = "incident_brief"


@dataclass
class Message:
    type: MessageType
    sender: str
    payload: dict
    ts: float = field(default_factory=time.time)

    def to_json(self) -> str:
        return json.dumps(
            {"type": self.type.value, "sender": self.sender,
             "payload": self.payload, "ts": self.ts}
        )

    @classmethod
    def from_row(cls, row) -> "Message":
        return cls(
            type=MessageType(row[0]), sender=row[1],
            payload=json.loads(row[2]), ts=row[3],
        )
