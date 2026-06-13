"""Transport abstraction — agents NEVER import the Band SDK directly.

LocalBus is a fully working in-memory transport used for development and
as the deterministic demo-recording path. Every message is mirrored to
SQLite so the dashboard and the Narrator can read room history, and so
incidents survive a crash (risk-register backup).

BandTransport is the real integration point. Day 1 checklist VERIFIED
against docs.band.ai (2026-06-13):
  1. SDK: pip/uv package `band-sdk`, import `thenvoi`. Fully async.
     `Agent.create(adapter=..., agent_id=..., api_key=..., ws_url=...,
     rest_url=...)` then `await agent.run()`. Each ARGUS agent needs an
     agent_id + api_key registered on the Band platform (agent_config.yaml).
  2. Push subscription: yes — WebSocket channels deliver room messages.
     CAVEAT: routing is @mention-based, so chain messages should
     @mention the receiving agent (canary -> @argus-drift, etc.).
  3. Recruitment: yes — Participants API adds/removes room participants;
     AgentToolsProtocol exposes participant ops to agents, so the Broker
     can genuinely recruit the Narrator.
  4. Payload: PlatformMessage has `content: str` + `metadata` dict; no
     documented size limit. Serialize Message.payload as JSON into
     content (or metadata) — drift reports fit fine.
Remaining design question: ARGUS agents are deterministic (no LLM), so
they need a minimal custom adapter rather than LangGraphAdapter — check
the adapter protocol in docs.band.ai/integrations/sdks/architecture.md.
"""

import json
import sqlite3
from collections import defaultdict
from typing import Callable, Protocol

from argus_band.message_types import Message, MessageType

Handler = Callable[[str, Message], None]


class Transport(Protocol):
    def subscribe(self, room: str, handler: Handler) -> None: ...
    def publish(self, room: str, message: Message) -> None: ...
    def history(self, room: str) -> list[Message]: ...


class LocalBus:
    def __init__(self, db_path: str = ":memory:"):
        self._handlers: dict[str, list[Handler]] = defaultdict(list)
        self._db = sqlite3.connect(db_path)
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS messages "
            "(room TEXT, type TEXT, sender TEXT, payload TEXT, ts REAL)"
        )
        self._db.commit()

    def subscribe(self, room: str, handler: Handler) -> None:
        self._handlers[room].append(handler)

    def publish(self, room: str, message: Message) -> None:
        self._db.execute(
            "INSERT INTO messages VALUES (?, ?, ?, ?, ?)",
            (room, message.type.value, message.sender,
             json.dumps(message.payload), message.ts),
        )
        self._db.commit()
        # Synchronous fan-out, including back to the sender (agents filter
        # by message type, mirroring how a real room broadcast behaves).
        for handler in list(self._handlers[room]):
            handler(room, message)

    def history(self, room: str) -> list[Message]:
        rows = self._db.execute(
            "SELECT type, sender, payload, ts FROM messages "
            "WHERE room = ? ORDER BY ts", (room,),
        ).fetchall()
        return [
            Message(type=MessageType(t), sender=s,
                    payload=json.loads(p), ts=ts)
            for t, s, p, ts in rows
        ]


# The real Band platform transport lives in argus_band/band_transport.py
# (kept separate so this module stays stdlib-only and LocalBus works
# without band-sdk installed).
