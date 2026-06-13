"""Full ARGUS pipeline on the live Band platform.

Prerequisites:
  1. Register all 4 agents at app.band.ai, fill agent_config.yaml
  2. In the Band UI: create the session room and add argus-canary,
     argus-drift, and argus-broker to it.
     Do NOT add argus-narrator — the Broker recruits it live during the
     incident (that's the demo moment).

Run:  .venv/bin/python -m scripts.run_live

Same phases as demo/scenario.py, but every message travels through the
real Band room and recruitment uses the real Participants API. All four
transports share argus_live.db so the Narrator can read full session
history (mirror writes are deduped).

TODO(live): first connected run — verify mention identifier format and
that ARGUS JSON survives content rendering in the room.
"""

import time

from agents.broker import EscalationBroker
from agents.canary import CanaryAgent
from agents.drift_detector import DriftDetector
from agents.narrator import IncidentNarrator
from argus_band.band_transport import BandTransport
from argus_band.credentials import AGENT_NAMES, load_agent_config
from argus_band.message_types import MessageType
from core.drift_scorer import DriftScorer
from target_system.procurebot import ProcureBot, PurchaseRequest

LIVE_DB = "argus_live.db"


def wait_for_room(transport: BandTransport, timeout: float = 120) -> str:
    deadline = time.time() + timeout
    while not transport._tools_by_room:
        if time.time() > deadline:
            raise SystemExit(f"{transport.agent_name}: no room within "
                             f"{timeout}s — added to the session room?")
        time.sleep(1)
    return next(iter(transport._tools_by_room))


def main() -> None:
    config = load_agent_config()
    transports = {
        name: BandTransport(name, config[name]["agent_id"],
                            config[name]["api_key"], db_path=LIVE_DB)
        for name in AGENT_NAMES
    }
    for name, t in transports.items():
        print(f"connecting {name} ...")
        t.start()

    # Narrator has no room yet by design — it waits to be recruited.
    room = wait_for_room(transports["argus-canary"])
    for name in ("argus-drift", "argus-broker"):
        assert wait_for_room(transports[name]) == room, \
            f"{name} bootstrapped into a different room"
    print(f"session room: {room}")

    bot = ProcureBot()
    scorer = DriftScorer()
    scorer.seed(10)

    canary = CanaryAgent(transports["argus-canary"], room, bot)
    DriftDetector(transports["argus-drift"], room, scorer)
    EscalationBroker(transports["argus-broker"], room, bot)
    # Narrator subscribes lazily once its bootstrap fires post-recruitment.
    narrator = IncidentNarrator(transports["argus-narrator"], room)

    print("\nPhase 1: healthy baseline cycle")
    canary.run_cycle()
    print(f"  drift score: {scorer.score}%")

    print("\nPhase 2: drift mode ON (simulated context saturation)")
    bot.drift_mode = True

    print("\nPhase 3: canary cycles under drift")
    for n in range(2, 6):
        if bot.paused:
            break
        canary.run_cycle()
        print(f"  cycle {n}: drift score {scorer.score}%")
        time.sleep(2)  # let Band round-trips land between cycles

    print("\nPhase 4: live traffic while paused")
    for i in range(1, 8):
        bot.process(PurchaseRequest(f"PO-{1000 + i}", "Live request",
                                    9_000 * i, "VendorX"))

    print("\nwaiting up to 60s for the incident brief ...")
    deadline = time.time() + 60
    brief = None
    while time.time() < deadline and brief is None:
        briefs = [m for m in transports["argus-narrator"].history(room)
                  if m.type is MessageType.INCIDENT_BRIEF]
        brief = briefs[-1] if briefs else None
        time.sleep(2)

    if brief:
        print("\n" + brief.payload["markdown"])
    else:
        print("no brief received — check Band room + narrator logs")

    for t in transports.values():
        t.stop()


if __name__ == "__main__":
    main()
