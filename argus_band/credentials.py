"""Load per-agent Band credentials from agent_config.yaml."""

from pathlib import Path

import yaml

AGENT_NAMES = ["argus-canary", "argus-drift", "argus-broker", "argus-narrator"]


def load_agent_config(path: str = "agent_config.yaml") -> dict[str, dict]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(
            f"{path} not found — copy agent_config.yaml.example and fill in "
            "credentials from app.band.ai"
        )
    config = yaml.safe_load(p.read_text())
    missing = [n for n in AGENT_NAMES
               if not config.get(n, {}).get("agent_id")
               or not config.get(n, {}).get("api_key")]
    if missing:
        raise ValueError(f"agent_config.yaml missing credentials for: {missing}")
    return config
