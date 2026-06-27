import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import json
from collections import Counter

import pandas as pd
import streamlit as st
from config import AUDIT_LOG_PATH

st.set_page_config(page_title="Audit Dashboard", page_icon="📊", layout="wide")
st.title("📊 Audit Dashboard")


# ── Log loader ─────────────────────────────────────────────────────────────────
def load_audit_log(path: str) -> list[dict]:
    records = []
    try:
        with open(path, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except FileNotFoundError:
        st.error(f"Audit log not found at `{path}`. Check `AUDIT_LOG_PATH`.")
    except PermissionError:
        st.error(f"Permission denied reading `{path}`.")
    return records


# ── Refresh control ────────────────────────────────────────────────────────────
_, col_refresh = st.columns([8, 1])
with col_refresh:
    refresh = st.button("Refresh", use_container_width=True)

if refresh or "audit_records" not in st.session_state:
    st.session_state.audit_records = load_audit_log(AUDIT_LOG_PATH)

records = st.session_state.audit_records

if not records:
    st.info("No audit records to display.")
    st.stop()

# ── Parse ──────────────────────────────────────────────────────────────────────
df = pd.DataFrame(records)
df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True, errors="coerce")
df = df.dropna(subset=["timestamp"])
df["hour"] = df["timestamp"].dt.floor("h")
df["day"] = df["timestamp"].dt.floor("D")

# ── Summary metrics ────────────────────────────────────────────────────────────
total = len(df)
success_count = (df["status"] == "success").sum()
success_rate = (success_count / total * 100) if total else 0.0

m1, m2, m3 = st.columns(3)
m1.metric("Total Queries", total)
m2.metric("Successful", int(success_count))
m3.metric("Success Rate", f"{success_rate:.1f}%")

st.markdown("---")

# ── Status breakdown ───────────────────────────────────────────────────────────
st.subheader("Status Breakdown")

status_counts = df["status"].value_counts().to_dict()
for s in ("success", "guard_blocked", "validation_failed", "execution_failed"):
    status_counts.setdefault(s, 0)

status_df = pd.DataFrame.from_dict(
    status_counts, orient="index", columns=["count"]
).sort_values("count", ascending=False)

st.bar_chart(status_df["count"])

st.markdown("---")

# ── Volume over time ───────────────────────────────────────────────────────────
st.subheader("Query Volume Over Time")

time_grain = st.radio(
    "Group by",
    options=["Hour", "Day"],
    horizontal=True,
    label_visibility="collapsed",
)
grain_col = "hour" if time_grain == "Hour" else "day"

volume = (
    df.groupby(grain_col).size().rename("queries").reset_index().set_index(grain_col)
)
st.line_chart(volume["queries"])

st.markdown("---")

# ── Top error reasons ──────────────────────────────────────────────────────────
st.subheader("Top 5 Error Reasons")

errors = df[df["error_reason"].notna() & (df["error_reason"] != "")]
if errors.empty:
    st.success("No errors recorded.")
else:
    top_errors = Counter(errors["error_reason"]).most_common(5)
    for rank, (reason, count) in enumerate(top_errors, start=1):
        st.markdown(f"**{rank}.** {reason} — `{count}` occurrence(s)")

st.markdown("---")
st.caption(f"Log file: `{os.path.abspath(AUDIT_LOG_PATH)}`")
