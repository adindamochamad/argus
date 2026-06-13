"""Streamlit monitoring UI — reads the Band room mirror in SQLite.

    streamlit run dashboard/app.py
"""

import json
import sqlite3

import streamlit as st

from config.settings import DB_PATH, DRIFT_ALERT_THRESHOLD, ROLLING_WINDOW_SIZE

st.set_page_config(page_title="ARGUS", page_icon="🔮", layout="wide")
st.title("🔮 ARGUS — Multi-Agent Production Sentinel")

conn = sqlite3.connect(DB_PATH)
rows = conn.execute(
    "SELECT room, type, sender, payload, ts FROM messages ORDER BY ts"
).fetchall()

if not rows:
    st.info("No sessions yet — run `python3 -m demo.scenario` first.")
    st.stop()

rooms = sorted({r[0] for r in rows}, reverse=True)
room = st.selectbox("Session room", rooms)
msgs = [r for r in rows if r[0] == room]

# Rolling drift score recomputed from canary results
window: list[bool] = []
scores = []
for _, type_, _, payload, ts in msgs:
    if type_ != "canary_result":
        continue
    window.append(json.loads(payload)["passed"])
    window = window[-ROLLING_WINDOW_SIZE:]
    scores.append(100 * sum(1 for p in window if not p) / len(window))

col1, col2 = st.columns([2, 1])
with col1:
    st.subheader("Drift score timeline")
    st.line_chart({"drift score %": scores,
                   "threshold": [DRIFT_ALERT_THRESHOLD] * len(scores)})
with col2:
    st.subheader("Room feed")
    for _, type_, sender, payload, ts in msgs:
        if type_ == "incident_brief":
            st.markdown(json.loads(payload)["markdown"])
        else:
            st.text(f"[{type_}] {sender}")
            st.json(json.loads(payload), expanded=False)
