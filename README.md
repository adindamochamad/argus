# 🔮 ARGUS — Multi-Agent Production Sentinel

> *"86% of enterprise AI agent deployments fail in production. ARGUS catches why — before the damage is done."*

ARGUS is a multi-agent sentinel that monitors the **behavioral health** of other AI agent systems in production. Existing tools (Datadog, LangSmith) monitor infrastructure — latency, tokens, errors. Nobody monitors whether an agent is still making the *right decisions*. ARGUS does, via four specialist agents coordinating through [Band](https://band.ai).

Built solo for the **Band of Agents Hackathon** (lablab.ai, June 12–19 2026).

## Architecture

```
TARGET SYSTEM (ProcureBot: Planner → Executor → Reviewer → Output)
        ▲ synthetic probes                 │ pause/resume
        │                                  ▼
┌────────────────── BAND ROOM (shared coordination layer) ─────────────────┐
│  Canary ──results──▶ Drift Detector ──alert──▶ Escalation Broker         │
│                                                      │ recruit           │
│                                                      ▼                   │
│                                             Incident Narrator ──▶ human  │
└───────────────────────────────────────────────────────────────────────────┘
```

All inter-agent communication happens **through the Band room** — no direct calls, no shared state outside the room. See [docs/PLAN.md](docs/PLAN.md) for the full design document.

## Quickstart

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # fill in keys (demo runs without them)

python3 -m demo.scenario    # run the full end-to-end demo (LocalBus, no creds needed)
streamlit run dashboard/app.py   # optional: live monitoring UI
python3 -m tests.test_pipeline   # pipeline smoke test
```

### Running on the live Band platform

1. Register the 4 agents at [app.band.ai](https://app.band.ai) (`argus-canary`, `argus-drift`, `argus-broker`, `argus-narrator`)
2. `cp agent_config.yaml.example agent_config.yaml` and fill in each `agent_id` + `api_key`
3. In the Band UI, create a session room and add **canary, drift, broker only** (the Broker recruits the Narrator live)
4. `.venv/bin/python -m scripts.live_smoke` — one-agent hello-world first
5. `.venv/bin/python -m scripts.run_live` — full pipeline through the real Band room

The demo scenario: ProcureBot runs healthy → drift mode is triggered (simulating context-window saturation) → Canary probes fail → Drift Detector breaches threshold → Broker pauses intake and recruits the Narrator → a structured incident brief lands in `incidents/`.

## Repo layout

```
agents/           the 4 ARGUS agents (canary, drift_detector, broker, narrator)
argus_band/       transport abstraction: LocalBus + BandTransport (named argus_band because the SDK's import name is `band`)
target_system/    mock ProcureBot procurement workflow with a drift_mode toggle
core/             golden test library + drift scoring
demo/             reproducible demo scenario
dashboard/        Streamlit monitoring UI
config/           thresholds + environment settings
```

## Status

- [x] Full pipeline end-to-end on LocalBus transport
- [x] Band SDK verified + `BandTransport` written against installed SDK v1.0.0 (live run pending agent registration at app.band.ai)
- [ ] LLM-polished incident briefs via AI/ML API (template fallback works)
- [ ] Dashboard drift timeline
- [ ] Demo video + deck
