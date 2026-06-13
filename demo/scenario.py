"""Reproducible end-to-end demo scenario.

    python3 -m demo.scenario

Phase 1: ProcureBot healthy, canary probes all pass.
Phase 2: drift mode triggered (simulated context-window saturation).
Phase 3: canary cycles accumulate failures until the rolling drift
         score breaches threshold → alert → HIGH severity → intake
         paused → Narrator recruited → incident brief generated.
Phase 4: live requests arrive but are safely queued, not processed.

Fully deterministic: no LLM calls, no network. Safe to record.
"""

import time

from agents.broker import EscalationBroker
from agents.canary import CanaryAgent
from agents.drift_detector import DriftDetector
from agents.narrator import IncidentNarrator
from argus_band.client import LocalBus
from argus_band.message_types import Message, MessageType
from config.settings import DB_PATH
from core.drift_scorer import DriftScorer
from target_system.procurebot import ProcureBot, PurchaseRequest

BANNER = {
    MessageType.CANARY_RESULT: "🐤 CANARY ",
    MessageType.DRIFT_ALERT: "📈 DRIFT  ",
    MessageType.BROKER_DECISION: "⚖️  BROKER ",
    MessageType.RECRUIT: "📣 RECRUIT",
    MessageType.INCIDENT_BRIEF: "📋 BRIEF  ",
}


def console_feed(room: str, msg: Message) -> None:
    tag = BANNER[msg.type]
    if msg.type is MessageType.CANARY_RESULT:
        p = msg.payload
        status = "PASS" if p["passed"] else "FAIL"
        print(f"  {tag} [{status}] {p['test_id']}: expected "
              f"{p['expected']}, got {p['actual']}")
    elif msg.type is MessageType.DRIFT_ALERT:
        p = msg.payload
        print(f"  {tag} ⚠ drift score {p['drift_score']}% "
              f"(threshold {p['threshold']}%) — BREACH")
    elif msg.type is MessageType.BROKER_DECISION:
        p = msg.payload
        print(f"  {tag} severity={p['severity']} action={p['action']}")
    elif msg.type is MessageType.RECRUIT:
        print(f"  {tag} {msg.sender} recruits {msg.payload['agent']}")
    else:
        print(f"  {tag} incident brief posted to room + incidents/")


def main() -> None:
    room = f"argus-session-{int(time.time())}"
    bus = LocalBus(DB_PATH)
    bus.subscribe(room, console_feed)

    bot = ProcureBot()
    scorer = DriftScorer()
    scorer.seed(10)  # healthy probe history from "previous sessions"

    canary = CanaryAgent(bus, room, bot)
    DriftDetector(bus, room, scorer)
    EscalationBroker(bus, room, bot)
    IncidentNarrator(bus, room)

    print(f"\n═══ ARGUS session: {room} ═══")
    print("\n── Phase 1: ProcureBot healthy — baseline canary cycle ──")
    canary.run_cycle()
    print(f"   drift score: {scorer.score}%")

    print("\n── Phase 2: simulating context saturation (drift mode ON) ──")
    bot.drift_mode = True

    print("\n── Phase 3: canary cycles under drift ──")
    for n in range(2, 6):
        if bot.paused:
            break
        print(f"   cycle {n}:")
        canary.run_cycle()
        print(f"   drift score: {scorer.score}%")

    print("\n── Phase 4: live traffic arrives while paused ──")
    live = 0
    for i in range(1, 8):
        bot.process(PurchaseRequest(
            f"PO-{1000 + i}", "Live purchase request", 9_000 * i, "VendorX"))
        live += 1
    print(f"   {live} live requests safely queued "
          f"({len(bot.pending_queue)} total held incl. in-flight probes, "
          "0 processed during incident)")

    briefs = [m for m in bus.history(room)
              if m.type is MessageType.INCIDENT_BRIEF]
    print("\n═══ Incident brief ═══\n")
    print(briefs[-1].payload["markdown"] if briefs else "(no brief generated!)")

    print("═══ Without ARGUS vs with ARGUS ═══")
    print("  without: drift undetected → bad approvals accumulate until audit")
    print(f"  with:    caught in {scorer.sample_count} probes, intake paused, "
          f"{len(bot.pending_queue)} decisions held for human review")


if __name__ == "__main__":
    main()
