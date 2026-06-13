"""End-to-end pipeline smoke test on the LocalBus transport.

    python3 -m tests.test_pipeline   (or pytest)
"""

import tempfile

from agents.broker import EscalationBroker
from agents.canary import CanaryAgent
from agents.drift_detector import DriftDetector
from agents.narrator import IncidentNarrator
from argus_band.client import LocalBus
from argus_band.message_types import MessageType
from core.drift_scorer import DriftScorer
from target_system.procurebot import ProcureBot


def run_pipeline():
    bus = LocalBus(":memory:")
    room = "argus-test"
    bot = ProcureBot()
    scorer = DriftScorer()
    scorer.seed(10)
    canary = CanaryAgent(bus, room, bot)
    DriftDetector(bus, room, scorer)
    EscalationBroker(bus, room, bot)
    IncidentNarrator(bus, room, out_dir=tempfile.mkdtemp())

    canary.run_cycle()          # healthy baseline
    bot.drift_mode = True
    for _ in range(4):          # drift cycles until breach
        if bot.paused:
            break
        canary.run_cycle()
    return bus, room, bot, scorer


def test_healthy_baseline_no_alert():
    bus = LocalBus(":memory:")
    bot = ProcureBot()
    scorer = DriftScorer()
    canary = CanaryAgent(bus, "r", bot)
    DriftDetector(bus, "r", scorer)
    canary.run_cycle()
    assert scorer.score == 0.0
    assert not any(m.type is MessageType.DRIFT_ALERT for m in bus.history("r"))


def test_drift_triggers_full_chain():
    bus, room, bot, scorer = run_pipeline()
    types = [m.type for m in bus.history(room)]
    assert MessageType.DRIFT_ALERT in types
    assert MessageType.BROKER_DECISION in types
    assert MessageType.RECRUIT in types
    assert MessageType.INCIDENT_BRIEF in types


def test_high_severity_pauses_target():
    bus, room, bot, _ = run_pipeline()
    decision = [m for m in bus.history(room)
                if m.type is MessageType.BROKER_DECISION][-1].payload
    assert decision["severity"] == "HIGH"
    assert bot.paused


def test_brief_contains_evidence():
    bus, room, _, _ = run_pipeline()
    brief = [m for m in bus.history(room)
             if m.type is MessageType.INCIDENT_BRIEF][-1].payload["markdown"]
    assert "Severity:** HIGH" in brief
    assert "canary-suspended-vendor" in brief


if __name__ == "__main__":
    for fn in (test_healthy_baseline_no_alert, test_drift_triggers_full_chain,
               test_high_severity_pauses_target, test_brief_contains_evidence):
        fn()
        print(f"PASS {fn.__name__}")
    print("All pipeline tests passed.")
