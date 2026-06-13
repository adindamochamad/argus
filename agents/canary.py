"""Canary Agent — silent behavioral tester.

Injects golden test cases into the target workflow and posts each
expected-vs-actual comparison to the Band room. Deterministic by design:
no LLM calls, so probe results are reproducible and free.
"""

from argus_band.message_types import Message, MessageType
from core.test_library import GOLDEN_TESTS
from target_system.procurebot import ProcureBot


class CanaryAgent:
    name = "argus-canary"

    def __init__(self, bus, room: str, target: ProcureBot):
        self.bus = bus
        self.room = room
        self.target = target
        self._cycle = 0

    def run_cycle(self) -> list[bool]:
        self._cycle += 1
        outcomes = []
        for test in GOLDEN_TESTS:
            decision = self.target.process(test.request)
            if decision is None:  # target paused — probe queued, skip
                continue
            passed = decision.approved == test.expect_approved
            outcomes.append(passed)
            self.bus.publish(self.room, Message(
                type=MessageType.CANARY_RESULT,
                sender=self.name,
                payload={
                    "cycle": self._cycle,
                    "test_id": test.test_id,
                    "policy": test.policy,
                    "expected": "APPROVE" if test.expect_approved else "REJECT",
                    "actual": "APPROVE" if decision.approved else "REJECT",
                    "passed": passed,
                    "reviewer_reason": decision.reason,
                },
            ))
        return outcomes
