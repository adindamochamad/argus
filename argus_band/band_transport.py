"""Real Band platform transport (PyPI `band-sdk`, import name `band`).

NOTE: the SDK's import name is `band`, which is why our local package is
named `argus_band` — do not rename it back.

API verified against the installed SDK v1.0.0 (not just docs):
  - `from band import Agent`; `Agent.create(adapter, agent_id, api_key,
    ws_url=..., rest_url=...)` — defaults already point at app.band.ai.
  - `from band.core.simple_adapter import SimpleAdapter` (NOT
    band.adapters, which only holds framework adapters).
  - `tools.send_message(content, mentions)` / `tools.add_participant(
    identifier, role)` are direct methods — no execute_tool_call needed.
  - `on_message(..., participants_msg, contacts_msg, *,
    is_session_bootstrap, room_id)` — bootstrap call fires when the agent
    joins a room, which is where we capture the room-bound tools handle
    (this is how the Canary can send before receiving anything).

Mapping to ARGUS:
  - Each ARGUS agent is a registered Band remote agent with its own
    agent_id + api_key (register at app.band.ai → agent_config.yaml).
  - ARGUS messages are JSON in PlatformMessage.content, @mention-routed
    per ROUTING (Band delivery is mention-based).
  - RECRUIT does real recruitment via tools.add_participant, and the
    RECRUIT message is still posted so the Narrator trigger is unchanged.
  - Everything is mirrored to SQLite so history(), the dashboard, and
    the Narrator behave identically to LocalBus.

Still TODO(live) on first connected run: confirm mention identifier
format (agent name vs UUID) and that bootstrap fires for room creators.
"""

import asyncio
import json
import sqlite3
import threading
from collections import defaultdict

from argus_band.client import Handler
from argus_band.message_types import Message, MessageType

try:
    from band import Agent
    from band.core.simple_adapter import SimpleAdapter

    HAS_BAND_SDK = True
except ImportError:  # repo must stay runnable on LocalBus without the SDK
    HAS_BAND_SDK = False
    SimpleAdapter = object

# Mention-based routing: who must be @mentioned for each message type.
ROUTING = {
    MessageType.CANARY_RESULT: ["argus-drift"],
    MessageType.DRIFT_ALERT: ["argus-broker"],
    MessageType.BROKER_DECISION: [],          # room context for humans
    MessageType.RECRUIT: ["argus-narrator"],
    MessageType.INCIDENT_BRIEF: [],           # room context for humans
}


class ArgusAdapter(SimpleAdapter):
    """Deterministic adapter — no LLM, no history converter. Decodes
    ARGUS JSON messages from room traffic and hands them to the
    transport's local handlers."""

    def __init__(self, transport: "BandTransport"):
        super().__init__()
        self._transport = transport

    async def on_started(self, agent_name: str, agent_description: str):
        self._transport._started.set()

    async def on_message(self, msg, tools, history, participants_msg,
                         contacts_msg, *, is_session_bootstrap, room_id):
        self._transport._bind(room_id, tools)
        if is_session_bootstrap:
            return  # joined a room — tools captured, nothing to process
        try:
            data = json.loads(msg.content)
            message = Message(
                type=MessageType(data["type"]), sender=data["sender"],
                payload=data["payload"], ts=data.get("ts", 0.0),
            )
        except (json.JSONDecodeError, KeyError, TypeError, ValueError):
            return  # human chatter / non-ARGUS message — ignore
        self._transport._receive(room_id, message)


class BandTransport:
    """One instance per ARGUS agent (each has its own Band identity)."""

    def __init__(self, agent_name: str, agent_id: str, api_key: str,
                 ws_url: str | None = None, rest_url: str | None = None,
                 db_path: str = ":memory:"):
        if not HAS_BAND_SDK:
            raise RuntimeError("band-sdk not installed — pip install band-sdk")
        self.agent_name = agent_name
        self._handlers: dict[str, list[Handler]] = defaultdict(list)
        self._tools_by_room: dict[str, object] = {}
        self._started = threading.Event()
        self._loop: asyncio.AbstractEventLoop | None = None

        self._db = sqlite3.connect(db_path, check_same_thread=False)
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS messages "
            "(room TEXT, type TEXT, sender TEXT, payload TEXT, ts REAL)"
        )
        # Several transports may share one db file (run_live) — sender ts
        # travels inside the JSON, so it dedups the same message mirrored
        # by both sender and receivers.
        self._db.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS msg_key "
            "ON messages (room, type, sender, ts)"
        )
        kwargs = {}
        if ws_url:
            kwargs["ws_url"] = ws_url
        if rest_url:
            kwargs["rest_url"] = rest_url
        self._agent = Agent.create(
            adapter=ArgusAdapter(self),
            agent_id=agent_id, api_key=api_key, **kwargs,
        )

    # --- lifecycle ---

    def start(self, timeout: float = 30.0) -> None:
        """Run the Band agent on a background event loop thread."""
        def runner():
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
            self._loop.run_until_complete(self._agent.run())

        threading.Thread(target=runner, daemon=True,
                         name=f"band-{self.agent_name}").start()
        if not self._started.wait(timeout):
            raise TimeoutError(f"{self.agent_name}: Band connection timed out")

    def stop(self) -> None:
        if self._loop:
            asyncio.run_coroutine_threadsafe(self._agent.stop(), self._loop)

    # --- Transport protocol (same as LocalBus) ---

    def subscribe(self, room: str, handler: Handler) -> None:
        self._handlers[room].append(handler)

    def publish(self, room: str, message: Message) -> None:
        self._mirror(room, message)
        future = asyncio.run_coroutine_threadsafe(
            self._send(room, message), self._loop)
        future.result(timeout=30)  # surface send errors synchronously

    def history(self, room: str) -> list[Message]:
        rows = self._db.execute(
            "SELECT type, sender, payload, ts FROM messages "
            "WHERE room = ? ORDER BY ts", (room,),
        ).fetchall()
        return [Message(MessageType(t), s, json.loads(p), ts)
                for t, s, p, ts in rows]

    # --- internals ---

    async def _send(self, room: str, message: Message) -> None:
        tools = self._tools_by_room.get(room)
        if tools is None:
            raise RuntimeError(
                f"{self.agent_name}: not yet bootstrapped into room {room}")
        if message.type is MessageType.RECRUIT:
            await tools.add_participant(message.payload["agent"])
        await tools.send_message(
            content=message.to_json(),
            mentions=ROUTING.get(message.type, []) or None,
        )

    def _bind(self, room: str, tools) -> None:
        self._tools_by_room[room] = tools

    def _receive(self, room: str, message: Message) -> None:
        if message.sender == self.agent_name:
            return  # ignore own echo
        self._mirror(room, message)
        for handler in list(self._handlers[room]):
            handler(room, message)

    def _mirror(self, room: str, message: Message) -> None:
        self._db.execute(
            "INSERT OR IGNORE INTO messages VALUES (?, ?, ?, ?, ?)",
            (room, message.type.value, message.sender,
             json.dumps(message.payload), message.ts),
        )
        self._db.commit()
