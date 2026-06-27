import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import requests
import streamlit as st
from config import API_BASE_URL

st.set_page_config(page_title="Query Chat", page_icon="💬", layout="wide")
st.title("💬 Query Chat")
st.caption("Ask natural-language questions about the logistics database.")

# ── Session state ──────────────────────────────────────────────────────────────
if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = None
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("Conversation")
    conv_id = st.session_state.conversation_id
    if conv_id:
        st.success(f"Active\n`{conv_id[:8]}…`")
    else:
        st.info("No active conversation.")

    if st.button("New Conversation", use_container_width=True):
        st.session_state.conversation_id = None
        st.session_state.chat_history = []
        st.rerun()

# ── Input form ─────────────────────────────────────────────────────────────────
with st.form("query_form", clear_on_submit=True):
    question = st.text_input(
        "Your question",
        placeholder="e.g. How many orders were placed in the last 30 days?",
    )
    submitted = st.form_submit_button("Ask", use_container_width=True)

if submitted and question.strip():
    payload = {"question": question.strip()}
    if st.session_state.conversation_id:
        payload["conversation_id"] = st.session_state.conversation_id

    with st.spinner("Querying…"):
        try:
            response = requests.post(
                f"{API_BASE_URL}/query",
                json=payload,
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()
            error_msg = None
        except requests.exceptions.ConnectionError:
            data = None
            error_msg = "Cannot connect to the backend. Is the FastAPI server running on port 8080?"
        except requests.exceptions.Timeout:
            data = None
            error_msg = "Request timed out after 30 seconds."
        except requests.exceptions.HTTPError as exc:
            data = None
            error_msg = f"HTTP {exc.response.status_code}: {exc.response.text}"
        except Exception as exc:
            data = None
            error_msg = str(exc)

    if data is not None:
        st.session_state.conversation_id = data.get("conversation_id")
    st.session_state.chat_history.append(
        {"question": question.strip(), "result": data, "error": error_msg}
    )
    st.rerun()

elif submitted and not question.strip():
    st.warning("Please enter a question before submitting.")

# ── Chat history ───────────────────────────────────────────────────────────────
if not st.session_state.chat_history:
    st.markdown("---")
    st.markdown("No queries yet. Ask something above to get started.")
else:
    for entry in reversed(st.session_state.chat_history):
        with st.chat_message("user"):
            st.markdown(entry["question"])

        with st.chat_message("assistant"):
            if entry["error"]:
                st.error(entry["error"])
                continue

            result = entry["result"]
            status = result.get("status", "")

            if status == "guard_blocked":
                st.error(
                    f"**Blocked by input guard.**  \n"
                    f"{result.get('error_reason', 'No details.')}"
                )
            elif status == "validation_failed":
                st.warning(
                    f"**SQL validation failed.**  \n"
                    f"{result.get('error_reason', 'No details.')}"
                )
            elif status == "execution_failed":
                st.error(
                    f"**SQL execution failed.**  \n"
                    f"{result.get('error_reason', 'No details.')}"
                )
            elif status == "success":
                import pandas as pd

                rows = result.get("rows", [])
                if rows:
                    st.dataframe(
                        pd.DataFrame(rows),
                        use_container_width=True,
                        hide_index=True,
                    )
                    st.caption(f"{result.get('row_count', len(rows))} row(s) returned.")
                else:
                    st.info("Query succeeded but returned no rows.")

                sql = result.get("sql")
                if sql:
                    with st.expander("View SQL query"):
                        st.code(sql, language="sql")

                analysis = result.get("analysis")
                if analysis:
                    st.markdown("**Analysis**")
                    st.markdown(analysis)
            else:
                st.warning(
                    f"Unexpected status `{status}`.  \n"
                    f"{result.get('error_reason', '')}"
                )
