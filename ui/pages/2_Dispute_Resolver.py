import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import requests
import streamlit as st
from config import API_BASE_URL

st.set_page_config(page_title="Dispute Resolver", page_icon="⚖️", layout="wide")
st.title("⚖️ Dispute Resolver")
st.caption(
    "Enter an order ID (e.g. `#42` or `42`) or a free-text customer complaint. "
    "Results are for internal CS use."
)

# ── Session state ──────────────────────────────────────────────────────────────
if "dispute_result" not in st.session_state:
    st.session_state.dispute_result = None
if "dispute_error" not in st.session_state:
    st.session_state.dispute_error = None

# ── Input form ─────────────────────────────────────────────────────────────────
with st.form("dispute_form", clear_on_submit=False):
    text_input = st.text_area(
        "Order ID or complaint",
        placeholder=(
            "e.g. #42\n"
            "or: Customer says their order was delivered to the wrong address and COD was collected."
        ),
        height=120,
    )
    col_submit, col_clear = st.columns([1, 1])
    with col_submit:
        submitted = st.form_submit_button("Analyse Dispute", use_container_width=True)
    with col_clear:
        cleared = st.form_submit_button(
            "Clear", use_container_width=True, type="secondary"
        )

if cleared:
    st.session_state.dispute_result = None
    st.session_state.dispute_error = None
    st.rerun()

if submitted:
    if not text_input.strip():
        st.warning("Please enter an order ID or complaint text.")
    else:
        st.session_state.dispute_result = None
        st.session_state.dispute_error = None

        with st.spinner("Analysing dispute…"):
            try:
                response = requests.post(
                    f"{API_BASE_URL}/dispute",
                    json={"text": text_input.strip()},
                    timeout=45,
                )
                response.raise_for_status()
                st.session_state.dispute_result = response.json()
            except requests.exceptions.ConnectionError:
                st.session_state.dispute_error = "Cannot connect to the backend. Is the FastAPI server running on port 8080?"
            except requests.exceptions.Timeout:
                st.session_state.dispute_error = "Request timed out after 45 seconds."
            except requests.exceptions.HTTPError as exc:
                st.session_state.dispute_error = (
                    f"HTTP {exc.response.status_code}: {exc.response.text}"
                )
            except Exception as exc:
                st.session_state.dispute_error = str(exc)

        st.rerun()

# ── Results ────────────────────────────────────────────────────────────────────
st.markdown("---")

if st.session_state.dispute_error:
    st.error(st.session_state.dispute_error)

elif st.session_state.dispute_result:
    result = st.session_state.dispute_result
    status = result.get("status", "")
    order_id = result.get("order_id")
    error_reason = result.get("error_reason")

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Order ID", f"#{order_id}" if order_id else "Not identified")
    with col2:
        status_label = {
            "success": "Resolved",
            "not_found": "Order Not Found",
            "guard_blocked": "Input Blocked",
            "extraction_failed": "ID Not Found",
            "case_build_failed": "Data Error",
        }.get(status, status.replace("_", " ").title())
        st.metric("Status", status_label)

    st.markdown("")

    if error_reason:
        st.error(f"**Could not resolve dispute.**  \n{error_reason}")
    else:
        case_summary = result.get("case_summary")
        response_draft = result.get("response_draft")

        if case_summary:
            st.markdown("#### Internal Case Summary")
            st.info(case_summary, icon="🔒")

        if response_draft:
            st.markdown("#### Customer-Facing Response Draft")
            st.caption("Copy this text to send to the customer.")
            st.text_area(
                label="response_draft",
                value=response_draft,
                height=200,
                label_visibility="collapsed",
            )

        if not case_summary and not response_draft:
            st.warning("Dispute processed but no summary or draft was generated.")

else:
    st.markdown("Submit a dispute above to see results here.")
