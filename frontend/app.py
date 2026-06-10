"""Company Brain - Streamlit Frontend."""

import sys
from pathlib import Path

# Ensure project root is on sys.path when Streamlit runs this file directly.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st

from frontend.api_client import APIClient
from frontend.views import chat, dashboard, documents, meetings, memory, reports, repositories

PAGES = {
    "Dashboard": dashboard,
    "Company Chat": chat,
    "Documents": documents,
    "Repositories": repositories,
    "Meetings": meetings,
    "Memory": memory,
    "Reports": reports,
}

st.set_page_config(
    page_title="Company Brain",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .main-header {
        font-size: 2rem;
        font-weight: 700;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown('<p class="main-header">🧠 Company Brain</p>', unsafe_allow_html=True)
    st.caption("Enterprise Knowledge Intelligence Platform")

    api_ok = APIClient().health_check()
    if api_ok:
        st.success("API Connected")
    else:
        st.error("API Offline")
        st.caption("Run: .\\run_backend.bat")

    gemini = APIClient().gemini_check()
    if gemini.get("ok"):
        st.success("Gemini API Ready")
    else:
        st.error("Gemini API Issue")
        st.caption(gemini.get("error", "Check GOOGLE_API_KEY in .env"))

    st.divider()
    selection = st.radio("Navigation", list(PAGES.keys()), label_visibility="collapsed")

PAGES[selection].show()
