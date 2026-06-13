"""Hello-world smoke test against the live Band platform (Day 1 deliverable).

Prerequisites:
  1. Register `argus-canary` at app.band.ai, fill agent_config.yaml
  2. In the Band UI: create a chat room and add argus-canary to it

Run:  .venv/bin/python -m scripts.live_smoke

Expected: connects, detects the room via session bootstrap, posts a
hello message you can see in the Band UI, and prints anything ARGUS-
shaped it receives for 60 seconds.
"""

import asyncio
import time

from argus_band.band_transport import BandTransport
from argus_band.credentials import load_agent_config


def main() -> None:
    creds = load_agent_config()["argus-canary"]
    t = BandTransport("argus-canary", creds["agent_id"], creds["api_key"])
    print("connecting to Band as argus-canary ...")
    t.start()
    print("connected. waiting for a room (add argus-canary to a room "
          "in the Band UI if you haven't) ...")

    deadline = time.time() + 120
    while not t._tools_by_room and time.time() < deadline:
        time.sleep(1)
    if not t._tools_by_room:
        raise SystemExit("no room bootstrap within 120s — is argus-canary "
                         "added to a room?")

    room = next(iter(t._tools_by_room))
    tools = t._tools_by_room[room]
    print(f"bound to room {room} — sending hello")
    asyncio.run_coroutine_threadsafe(
        tools.send_message(content="hello from ARGUS canary 🐤 "
                                   "(live smoke test)"),
        t._loop,
    ).result(timeout=30)
    print("sent — check the Band UI. listening 60s for replies ...")

    t.subscribe(room, lambda r, m: print(f"  received: {m.type.value} "
                                         f"from {m.sender}"))
    time.sleep(60)
    t.stop()
    print("smoke test done.")


if __name__ == "__main__":
    main()
