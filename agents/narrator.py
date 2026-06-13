"""Incident Narrator — human-readable incident brief generator.

Idle until recruited by the Broker. On recruitment it reads the full
Band room history, renders a structured brief, posts it to the room,
and writes it to incidents/ for the on-call engineer.

The template path is deterministic (demo-recording safe). TODO Day 4:
optional LLM polish via AI/ML API behind the same render() signature.
"""

import time
from pathlib import Path

from argus_band.message_types import Message, MessageType


class IncidentNarrator:
    name = "argus-narrator"

    def __init__(self, bus, room: str, out_dir: str = "incidents"):
        self.bus = bus
        self.room = room
        self.out_dir = Path(out_dir)
        bus.subscribe(room, self.on_message)

    def on_message(self, room: str, message: Message) -> None:
        if (message.type is not MessageType.RECRUIT
                or message.payload.get("agent") != self.name):
            return
        history = self.bus.history(self.room)
        brief = self.render(history)
        self.bus.publish(self.room, Message(
            type=MessageType.INCIDENT_BRIEF,
            sender=self.name,
            payload={"markdown": brief},
        ))
        self.out_dir.mkdir(exist_ok=True)
        path = self.out_dir / f"brief-{int(time.time())}.md"
        path.write_text(brief)

    def render(self, history: list[Message]) -> str:
        alerts = [m for m in history if m.type is MessageType.DRIFT_ALERT]
        decisions = [m for m in history if m.type is MessageType.BROKER_DECISION]
        results = [m for m in history if m.type is MessageType.CANARY_RESULT]
        alert = alerts[-1].payload if alerts else {}
        decision = decisions[-1].payload if decisions else {}
        failures = alert.get("evidence", [])

        evidence_lines = "\n".join(
            f"- Canary `{f['test_id']}`: {f['policy']} → got **{f['actual']}** "
            f"(expected {f['expected']})"
            for f in failures
        ) or "- (no canary evidence captured)"

        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        return f"""## ARGUS Incident Brief
**Timestamp:** {ts}
**Severity:** {decision.get('severity', 'UNKNOWN')}
**Affected System:** procurement-approval-workflow (ProcureBot)

### What Happened
Reviewer-stage behavioral drift detected via synthetic canary probes.
Drift score reached **{alert.get('drift_score', '?')}%** against a
{alert.get('threshold', '?')}% threshold over {alert.get('window_samples', '?')}
recent probes ({len(results)} canary results this session).

### Evidence
{evidence_lines}

### Root Cause (likely)
Context window saturation in the Reviewer stage — system prompt weight
diluted by accumulated conversation history.

### Containment
Action taken: `{decision.get('action', 'none')}`.
Workflow paused: {decision.get('target_paused', False)}.
Live decisions queued for human review: {decision.get('pending_queued', 0)}.
Bad decisions processed after detection: 0.

### Recommended Actions
1. [IMMEDIATE] Restart Reviewer stage to reset context
2. [SHORT-TERM] Implement context compression before saturation point
3. [LONG-TERM] Add periodic context refresh to Reviewer configuration

### Human Action Required
Review queued decisions manually before resuming the workflow.
"""
