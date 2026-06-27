import streamlit as st

st.set_page_config(
    page_title="Logistics Intelligence",
    page_icon="🚚",
    layout="wide",
)

st.title("🚚 Logistics Intelligence Platform")
st.markdown(
    """
    Use the sidebar to navigate:

    - **Query Chat** — ask natural-language questions about orders, riders, and shipments
    - **Dispute Resolver** — submit an order ID or complaint for automated CS case analysis
    - **Audit Dashboard** — query history, success rates, and error trends
    """
)

st.info(
    "The FastAPI backend must be running on `http://localhost:8080` before using "
    "the Query or Dispute pages. Start it with `uv run main.py`.",
    icon="ℹ️",
)
