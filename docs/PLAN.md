# 🔮 ARGUS
### *Multi-Agent Production Sentinel*

> **"In Greek mythology, Argus had 100 eyes and never slept. That's exactly what your agent system needs."**

---

## 📋 Table of Contents

1. [Hackathon Context](#hackathon-context)
2. [Project Overview](#project-overview)
3. [Problem Statement](#problem-statement)
4. [Solution Architecture](#solution-architecture)
5. [Agent Roles & Responsibilities](#agent-roles--responsibilities)
6. [Band Integration Design](#band-integration-design)
7. [Technical Stack](#technical-stack)
8. [Definition of Done (DoD)](#definition-of-done-dod)
9. [MVP Scope](#mvp-scope)
10. [Demo Scenario Script](#demo-scenario-script)
11. [7-Day Execution Plan](#7-day-execution-plan)
12. [Judging Criteria Alignment](#judging-criteria-alignment)
13. [Pitch Structure](#pitch-structure)
14. [Risk Register](#risk-register)
15. [Submission Checklist](#submission-checklist)

---

## 🏆 Hackathon Context

| Field | Detail |
|---|---|
| **Hackathon Name** | Band of Agents Hackathon |
| **Platform** | lablab.ai |
| **Timeline** | June 12–19, 2026 |
| **Kick-off** | June 12, 2026 — 10:00 PM WIB |
| **Submission Deadline** | June 19, 2026 |
| **Format** | Fully online, global |
| **Prize Pool** | $10,000+ |
| **Core Technology** | Band (`band.ai`) — shared interaction layer for AI agents |
| **Partner Tools** | AI/ML API ($10 credits), Featherless AI ($25 credits, code: `BOA26`) |
| **Participant** | Solo — Backend Developer (Python, PHP, R, C++, MySQL) |

### Judging Criteria (weighted priority)

| Criteria | Weight | How ARGUS addresses it |
|---|---|---|
| **Application of Technology** | High | Band adalah inti koordinasi — bukan wrapper, bukan notifikasi akhir |
| **Presentation** | High | Demo 3 menit dengan reveal moment yang dramatis |
| **Business Value** | High | 86% enterprise agent deployment gagal — ARGUS adalah solusinya |
| **Originality** | High | Tidak ada proyek lain yang tackle agent observability sebagai multi-agent problem |

### Minimum Requirements Compliance

- [x] Minimum 3 agents berkolaborasi melalui Band *(ARGUS punya 4)*
- [x] Meaningful Band usage — koordinasi terjadi **melalui** Band, bukan sebelum/sesudah workflow
- [x] Enterprise use case yang jelas — production reliability untuk multi-agent systems

---

## 🎯 Project Overview

**ARGUS** adalah multi-agent production sentinel yang memonitor enterprise AI agent workflows secara real-time. ARGUS mendeteksi ketika agent yang "kelihatan jalan normal" diam-diam mulai produce wrong outputs — dan mengkoordinasikan response sebelum manusia sadar ada masalah.

| | |
|---|---|
| **Tagline** | *"86% enterprise AI agent deployments fail in production. ARGUS catches why — before the damage is done."* |
| **Core Problem Solved** | Behavioral drift dan silent failure dalam multi-agent production systems |
| **Primary User** | Platform/DevOps engineers yang bertanggung jawab atas reliability enterprise agent systems |
| **Secondary User** | Engineering managers yang butuh visibility atas agent behavior di production |
| **Business Context** | Setiap perusahaan yang deploy multi-agent system untuk procurement, approval, customer support, atau operasi kritis |

---

## 🔥 Problem Statement

### Data yang Mendukung

Per Maret 2026:
- **86–89%** enterprise AI agent pilots gagal sebelum mencapai operational maturity
- **327%** pertumbuhan multi-agent architecture dalam 4 bulan terakhir (Databricks, 2026)
- **40%** enterprise applications akan embed AI agents di akhir 2026 (Gartner)
- **Penyebab utama kegagalan**: governance gaps, behavioral drift, integration failure — bukan model quality

### Root Cause yang Belum Ter-address

Existing monitoring tools (Datadog, Prometheus, LangSmith) mengukur **infrastruktur** — latency, token count, error rate. Tidak ada yang memonitor **behavioral consistency**: apakah agent masih membuat keputusan yang benar dibandingkan baseline-nya?

### The Scenario that Keeps Engineers Awake

```
Hari 1: Agent sistem approval berjalan sempurna.
Hari 3: Context window mulai degraded setelah ribuan turns.
Hari 4: Reviewer Agent mulai approve request yang seharusnya di-reject.
Hari 14: Audit menemukan 47 purchase approval yang salah.
         Total exposure: $340,000.
         Root cause: tidak ada yang monitoring behavioral drift.
```

### Framing Pertanyaan (dari BACKSTOP lesson)

> *"What happens when the agent is working, confident, and wrong?"*

Ini bukan failure yang ada di dokumentasi. Tidak ada error log. Tidak ada exception. Sistem berjalan normal — tapi outputnya sudah bergeser jauh dari yang seharusnya.

---

## 🏗️ Solution Architecture

```
┌─────────────────────────────────────────────────────────────┐
│           TARGET ENTERPRISE MULTI-AGENT SYSTEM              │
│   [Planner] → [Executor] → [Reviewer] → [Output Agent]     │
└───────────┬─────────────────────────────┬───────────────────┘
            │ observe                     │ observe
            ▼                             ▼
┌───────────────────────────────────────────────────────────────┐
│                  BAND — Shared Coordination Layer             │
│                                                               │
│  ┌──────────────┐    ┌──────────────┐    ┌────────────────┐  │
│  │ Canary Agent │───▶│Drift Detector│───▶│Escalation      │  │
│  │              │    │              │    │Broker          │  │
│  │ Injects      │    │ Monitors     │    │                │  │
│  │ synthetic    │    │ output       │    │ Decides:       │  │
│  │ test tasks   │    │ consistency  │    │ auto-fix /     │  │
│  │ silently     │    │ at handoffs  │    │ pause /        │  │
│  └──────────────┘    └──────────────┘    │ escalate       │  │
│                                          └───────┬────────┘  │
└──────────────────────────────────────────────────┼───────────┘
                                                   │ trigger
                                                   ▼
                                    ┌──────────────────────────┐
                                    │    Incident Narrator     │
                                    │                          │
                                    │  Generates structured    │
                                    │  brief: what failed,     │
                                    │  where, evidence, fix    │
                                    └────────────┬─────────────┘
                                                 │
                                                 ▼
                                    ┌──────────────────────────┐
                                    │  Human / On-call Eng.    │
                                    │  (informed, not alarmed) │
                                    └──────────────────────────┘
```

### Alur Koordinasi Melalui Band

1. **Canary Agent** inject synthetic task → kirim hasil ke **Band room**
2. **Drift Detector** subscribe ke Band room, analisis pola dari Canary + live handoff outputs
3. Jika anomali terdeteksi, Drift Detector post alert ke **Band room** dengan evidence
4. **Escalation Broker** subscribe ke alert, evaluate severity, post decision ke Band room
5. **Incident Narrator** trigger dari decision Broker, generate brief, post ke Band room + external channel

Semua komunikasi antar agent terjadi **melalui Band** — bukan direct call, bukan shared database, bukan message queue di luar Band.

---

## 🤖 Agent Roles & Responsibilities

### Agent 1: Canary Agent

| Attribute | Detail |
|---|---|
| **Nama** | `argus-canary` |
| **Peran** | Silent behavioral tester |
| **Trigger** | Scheduled (setiap N menit) + on-demand |
| **Input** | Workflow definition + test case library |
| **Output** | Test result dengan expected vs actual comparison |
| **Band behavior** | Post test results ke Band room sebagai structured message |

**Cara kerja:**
- Maintain library of *golden test cases* — input yang expected output-nya sudah diketahui
- Inject test tasks ke target workflow tanpa mengganggu real workload
- Bandingkan output aktual dengan expected baseline
- Jika deviation melebihi threshold, escalate ke Drift Detector melalui Band

**Kenapa ini bukan unit test biasa:**
Unit test dijalankan sebelum deployment. Canary dijalankan **saat system sedang berjalan** — mendeteksi drift yang terjadi setelah deployment, bukan sebelumnya.

---

### Agent 2: Drift Detector

| Attribute | Detail |
|---|---|
| **Nama** | `argus-drift` |
| **Peran** | Behavioral consistency monitor |
| **Trigger** | Event-driven (menerima input dari Canary + live handoff monitoring) |
| **Input** | Test results dari Canary + live output samples dari target agents |
| **Output** | Drift report dengan severity score, trend analysis, affected handoff points |
| **Band behavior** | Subscribe ke Band room, post drift reports dengan structured evidence |

**Cara kerja:**
- Maintain rolling window of agent outputs (last N decisions per agent)
- Kalkulasi behavioral baseline per agent per task type
- Deteksi statistical deviation: approval rate change, output length drift, confidence score shift
- Korelasikan dengan Canary results untuk triangulasi root cause
- Post drift alert ke Band room jika score melebihi threshold

**Metrik yang dimonitor:**
```
- Decision consistency rate (per agent, per task type)
- Output structure compliance (apakah format output masih sesuai schema)
- Handoff acceptance rate (apakah downstream agent menerima/menolak input upstream)
- Confidence score distribution drift
- Response latency pattern shift (bukan infra latency — behavioral latency)
```

---

### Agent 3: Escalation Broker

| Attribute | Detail |
|---|---|
| **Nama** | `argus-broker` |
| **Peran** | Triage dan response coordinator |
| **Trigger** | Event-driven (menerima alert dari Drift Detector melalui Band) |
| **Input** | Drift report dari Drift Detector |
| **Output** | Escalation decision + action directive |
| **Band behavior** | Read drift alerts dari Band room, post decision + recruit Incident Narrator ke room |

**Decision matrix:**

| Severity | Drift Score | Action | Response Time |
|---|---|---|---|
| LOW | < 15% | Log only, continue monitoring | Async |
| MEDIUM | 15–35% | Auto-adjust: re-inject system context | < 5 menit |
| HIGH | 35–60% | Pause new task intake, alert on-call | Immediate |
| CRITICAL | > 60% | Hard stop, rollback to last checkpoint | Immediate |

**Kenapa ini butuh agent, bukan rule engine:**
Rule engine tidak bisa mengevaluasi *konteks* dari drift — apakah ini karena model degradation, karena data distribution shift, atau karena upstream agent berubah behavior. Broker mengevaluasi kombinasi signal sebelum memutuskan.

---

### Agent 4: Incident Narrator

| Attribute | Detail |
|---|---|
| **Nama** | `argus-narrator` |
| **Peran** | Human-readable incident brief generator |
| **Trigger** | Recruited ke Band room oleh Escalation Broker |
| **Input** | Full Band room context: Canary results + Drift report + Broker decision |
| **Output** | Structured incident brief (markdown + JSON) |
| **Band behavior** | Masuk ke Band room, baca full context, generate brief, post ke room + webhook |

**Output format incident brief:**

```markdown
## ARGUS Incident Brief
**Timestamp:** 2026-06-17 14:32:07 WIB
**Severity:** HIGH
**Affected System:** procurement-approval-workflow-v2

### What Happened
Reviewer Agent behavioral drift detected at handoff point 3/4.
Approval rate for policy-violating requests increased from 0% (baseline)
to 34% over the last 6 hours (127 decisions).

### Evidence
- Canary test #47: submitted flagged PO request → approved (expected: rejected)
- Canary test #48: submitted duplicate vendor → approved (expected: rejected)
- Drift score: 52% (threshold: 35%)

### Root Cause (likely)
Context window saturation after ~800 turns. System prompt weight
diluted by accumulated conversation history.

### Affected Decisions
7 live decisions pending review. 0 already processed (workflow paused).

### Recommended Actions
1. [IMMEDIATE] Restart Reviewer Agent instance to reset context
2. [SHORT-TERM] Implement context compression at turn 500
3. [LONG-TERM] Add periodic context refresh to Reviewer Agent config

### Human Action Required
Review 7 queued decisions manually before resuming workflow.
Estimated review time: 12 minutes.
```

---

## 🔗 Band Integration Design

### Band Concepts yang Digunakan

| Band Concept | Cara ARGUS Menggunakannya |
|---|---|
| **Agent Rooms** | Setiap monitoring session adalah satu Band room — semua 4 agent berkomunikasi di sana |
| **Agent-to-Agent Messaging** | Canary → Drift → Broker → Narrator adalah chain messaging via Band |
| **Agent Recruitment** | Broker merekrut Narrator ke room saat incident terdeteksi |
| **Structured Context** | Setiap message di Band membawa typed payload (test result, drift report, decision) |
| **Human-in-the-Loop** | Narrator post ke room yang bisa diakses human on-call untuk approval/override |

### Band Room Lifecycle

```
1. ARGUS monitoring session dimulai
   → Room "argus-session-{timestamp}" dibuat
   → Canary + Drift Detector join room

2. Canary inject test → post result ke room
   → Drift Detector baca, analisis, post drift score

3. Jika drift terdeteksi:
   → Drift Detector post alert ke room
   → Escalation Broker (subscribe) masuk ke diskusi
   → Broker evaluate, post decision

4. Jika severity HIGH/CRITICAL:
   → Broker recruit Incident Narrator ke room
   → Narrator baca full room context
   → Narrator generate brief, post ke room
   → Webhook ke external channel (Slack/email/dashboard)

5. Human review & respond di room
   → Decision dicatat sebagai room context
   → Workflow resume atau rollback
```

### Band SDK Integration (Python)

```python
from band_sdk import BandClient, Agent, Room

class ArgusCanaryAgent(Agent):
    def __init__(self):
        super().__init__(
            name="argus-canary",
            description="Silent behavioral tester for enterprise agent workflows"
        )

    async def on_message(self, message, room: Room):
        # Handle messages dari Band room
        if message.type == "run_canary_cycle":
            results = await self.run_test_cycle(message.payload)
            await room.send({
                "type": "canary_results",
                "agent": self.name,
                "payload": results
            })

    async def run_test_cycle(self, workflow_config):
        # Inject synthetic tasks ke target workflow
        # Return comparison: expected vs actual
        pass
```

> ⚠️ **NOTE (Day 1):** Snippet di atas adalah *asumsi* API — belum diverifikasi terhadap docs.band.ai. Lihat checklist verifikasi di `argus_band/client.py`. Semua agent code menggunakan transport abstraction, bukan SDK langsung.

---

## 🛠️ Technical Stack

### Core

| Layer | Technology | Reasoning |
|---|---|---|
| **Language** | Python 3.11+ | Band SDK primary language, familiar dengan LangChain/LangGraph |
| **Agent Framework** | LangGraph | State machine untuk agent workflow yang complex, sudah familiar |
| **Band Integration** | Band Python SDK | Core coordination layer |
| **LLM Provider** | AI/ML API (hackathon credits) | Unified API ke berbagai model |
| **Fallback LLM** | Featherless AI (promo: BOA26) | Open-source models untuk inference |
| **Database** | SQLite (dev) / PostgreSQL (prod) | Store behavioral baselines, test results, incident log |
| **API Layer** | FastAPI | Expose webhook endpoints, health checks |

### Monitoring & Demo

| Component | Technology |
|---|---|
| **Mock Target System** | LangGraph multi-agent workflow (procurement approval) |
| **Dashboard** | Streamlit atau simple HTML/JS (real-time Band room feed) |
| **Drift Visualization** | Plotly (approval rate over time, drift score timeline) |
| **Incident Brief Output** | Markdown + JSON (post ke Band room + Slack webhook) |

### Scope Cuts (review keputusan, 12 Juni)

Diputuskan saat review sebelum scaffold — lihat alasan lengkap di riwayat review:

1. **ProcureBot bukan LangGraph asli** — satu module, 4 named stages, `drift_mode` flag. Juri menilai koordinasi ARGUS, bukan target system.
2. **Tidak ada LLM di Canary & Drift Detector** — deterministic comparison/statistik. LLM hanya di Narrator (dan opsional Broker). Demo reproducible, bebas rate limit.
3. **Live handoff monitoring DIPOTONG** — canary-only detection. Metrik yang di-ship: canary pass rate + approval-rate drift.
4. **FastAPI DIPOTONG** — webhook cukup `requests.post` dari Narrator.
5. **Dashboard = Streamlit baca SQLite** — bukan real-time websocket.
6. **DoD Level 3 = slide roadmap**, bukan code, sampai Day 6 malam.

### Folder Structure (as built)

```
argus/
├── agents/
│   ├── canary.py          # Canary Agent (deterministic)
│   ├── drift_detector.py  # Drift Detector Agent (deterministic)
│   ├── broker.py          # Escalation Broker Agent
│   └── narrator.py        # Incident Narrator (template; LLM polish TODO)
├── argus_band/    # local pkg renamed: SDK import name is `band`
│   ├── client.py          # Transport abstraction: LocalBus + BandTransport stub
│   └── message_types.py   # Typed message schemas
├── target_system/
│   └── procurebot.py      # Mock workflow, 4 stages, drift_mode flag
├── core/
│   ├── drift_scorer.py    # Rolling-window drift score
│   └── test_library.py    # Golden test case library
├── dashboard/
│   └── app.py             # Streamlit UI (reads SQLite room mirror)
├── config/
│   └── settings.py        # Thresholds, severity matrix, env
├── tests/
│   └── test_pipeline.py   # End-to-end pipeline tests
├── demo/
│   └── scenario.py        # Reproducible demo scenario
├── docs/
│   └── PLAN.md            # Dokumen ini
├── .env.example
├── requirements.txt
└── README.md
```

---

## ✅ Definition of Done (DoD)

### DoD Level 1 — Minimum Viable Demo (WAJIB untuk submission)

- [ ] **Band Integration**: Semua 4 agent terhubung ke Band dan berkomunikasi melalui Band room (bukan direct call) — *saat ini LocalBus; menunggu verifikasi SDK*
- [x] **Canary Agent**: Inject 5 synthetic test cases ke mock target workflow, post results ke room
- [x] **Drift Detector**: Terima Canary results dari room, kalkulasi drift score, post alert saat threshold terlampaui
- [x] **Escalation Broker**: Evaluate drift alert, post decision (severity classification) ke room
- [x] **Incident Narrator**: Generate structured incident brief dari room context
- [x] **Mock Target System**: ProcureBot 4-stage dengan drift_mode toggle
- [x] **Demo Scenario**: `python3 -m demo.scenario` — reproducible, deterministic
- [x] **Drift Simulation**: `bot.drift_mode = True`
- [ ] **Public GitHub Repo**: Clean README ✓; perlu push ke GitHub

### DoD Level 2 — Strong Submission (TARGET utama)

- [ ] **Drift Visualization**: Streamlit drift timeline (skeleton ada, perlu polish)
- [ ] **Side-by-Side Comparison**: "tanpa ARGUS" vs "dengan ARGUS"
- [ ] **Multiple Drift Types**: approval rate drift ✓ + output structure drift
- [x] **Auto-remediation**: Broker auto-fix (context refresh) untuk severity MEDIUM
- [ ] **Incident Brief Quality**: review & polish (LLM pass via AI/ML API)
- [ ] **Video Demo**: 3 menit
- [ ] **Slide Deck**: 8 slide

### DoD Level 3 — Winning Submission (STRETCH — slide roadmap saja sampai Day 6)

- [ ] Live deployed demo, historical pattern analysis, multi-workflow,
      room replay, configurable thresholds, test case builder

---

## 🎬 Demo Scenario Script

*(Lihat versi lengkap di riwayat dokumen — implementasi di `demo/scenario.py`.)*

- **0:00–0:30** — Setup the stakes: ProcureBot semua metrik hijau. *"It's not."*
- **0:30–1:30** — The reveal: ARGUS aktif, canary fail, drift breach, broker pause + recruit.
- **1:30–2:30** — The brief: Narrator generate incident brief dalam hitungan detik.
- **2:30–3:00** — The comparison: 0 bad approvals processed vs 47; caught in hours vs weeks.

> Catatan konsistensi angka (dari review): pre-seed history supaya rolling drift score koheren jika video di-pause. Implementasi saat ini: seed 10 healthy probes, breach di 40% setelah 3 drift cycles.

---

## 📅 7-Day Execution Plan

### Hari 1 — Jumat 12 Juni ✅ (scaffold + pipeline)
- [x] Setup repo struktur folder
- [x] Setup `.env.example`
- [x] **BONUS (target Hari 2–4): full pipeline end-to-end di LocalBus + tests**
- [ ] Baca full Band documentation (`docs.band.ai`) — **PRIORITAS #1 berikutnya**
- [ ] Verifikasi 4 Band primitives (checklist di `argus_band/client.py`)
- [ ] Connect satu agent ke Band asli — send/receive verified

### Hari 2 — Sabtu 13 Juni
- [ ] Implement `BandTransport` berdasarkan hasil verifikasi SDK
- [ ] Jalankan pipeline existing di atas Band transport (agents tidak berubah — hanya transport)
- [ ] Mulai dashboard polish jika Band lancar

### Hari 3 — Minggu 14 Juni
- [ ] Full chain via Band asli: Canary → Band → Drift → Band → Broker → Band → Narrator
- [ ] Tune thresholds, debounce, edge cases di Band transport (latency, ordering)

### Hari 4 — Senin 15 Juni
- [ ] Narrator LLM polish via AI/ML API (template tetap sebagai fallback deterministik)
- [ ] DoD Level 1 HARUS selesai hari ini (aturan terpenting di plan ini)

### Hari 5 — Selasa 16 Juni
- [ ] Demo scenario di Band asli, test 5x reproducible
- [ ] Dashboard: drift timeline + side-by-side comparison
- [ ] Test recording

### Hari 6 — Rabu 17 Juni
- [ ] Record video (3 menit), slide deck (8 slide), README final
- [ ] Deploy jika ada waktu

### Hari 7 — Kamis 18 Juni (Buffer)
- [ ] Final review, submit ke lablab.ai sebelum deadline 19 Juni

---

## 🎯 Judging Criteria Alignment

**Application of Technology** — Band bukan notification channel; Band adalah satu-satunya jalur komunikasi keempat agent. Kalau Band mati, ARGUS berhenti. *Menggunakan* vs *membutuhkan* Band.

**Presentation** — Problem dalam 30 detik, agent roles visible di room feed, value dalam angka konkret.

**Business Value** — 86–89% failure rate = market besar. Scalability: workflow → SDK → SaaS.

**Originality** — Agents monitoring agents: meta-layer yang hanya mungkin di multi-agent architecture.

---

## 🗣️ Pitch Structure

1. **Hook** — *"86% of enterprise AI agent deployments fail before reaching production scale."*
2. **Problem** — ProcureBot 3 hari, semua hijau, ternyata broken.
3. **Root Cause** — Tools monitor infrastructure. Nobody monitors behavior.
4. **Introducing ARGUS** — mitologi + satu diagram, 4 agent, Band di tengah.
5. **How It Works** — 4 agent cards, satu kalimat each.
6. **Live Demo Hasil** — incident brief + side-by-side.
7. **Business Value** — 0 bad decisions, caught in hours, briefed in seconds. *(Framing: $340K adalah illustrative scenario, bukan case study.)*
8. **CTA** — *"ARGUS doesn't make agents smarter. It makes sure you know when they stop being smart."*

---

## ⚠️ Risk Register

| Risk | Probability | Impact | Mitigation |
|---|---|---|---|
| Band SDK berbeda dari asumsi (recruitment/subscribe tidak ada) | **High** | **High** | Transport abstraction sudah jadi — agents tidak menyentuh SDK; LocalBus sebagai fallback hidup |
| LLM API rate limit saat demo | Medium | High | Pipeline deterministic tanpa LLM; Narrator template adalah recording path default |
| Mock target terlalu complex | ~~Medium~~ Closed | — | ProcureBot = 1 module, sudah jadi |
| Drift simulation tidak convincing | Low | High | drift_mode = approve-all, breach jelas di 40% |
| Band room state tidak persistent | Low | Medium | Semua message di-mirror ke SQLite (sudah jadi) |
| Solo fatigue hari 5–6 | Medium | Medium | DoD Level 1 selesai Day 4; pipeline sudah jalan Day 1 |
| Video recording kualitas buruk | Low | Medium | Test record hari 5, final hari 6 |

---

## 📦 Submission Checklist

- [ ] Project Title: **ARGUS — Multi-Agent Production Sentinel**
- [ ] Short Description (< 280 karakter)
- [ ] Long Description
- [ ] Tags: `Band`, `Python`, `Multi-Agent`, `AI/ML API`, `Featherless AI`, `Enterprise AI`, `Observability`
- [ ] Cover Image (1280×720px)
- [ ] Video Presentation (3–5 menit)
- [ ] Slide Presentation
- [ ] Public GitHub Repository
- [ ] Demo URL (atau video fallback)

---

*Living document — Band of Agents Hackathon (12–19 Juni 2026).*

*Last updated: 13 Juni 2026 — scaffold + full pipeline on LocalBus complete; Band SDK verification is the next gate.*
