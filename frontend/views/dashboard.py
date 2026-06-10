"""Streamlit Dashboard page."""

import streamlit as st

from frontend.api_client import APIClient
from frontend.components.ui import render_metric_card, render_page_header


def show():
    render_page_header(
        "Dashboard",
        "Overview of your Company Brain knowledge platform",
    )

    client = APIClient()

    try:
        metrics = client.get_metrics()
    except Exception as exc:
        st.error(f"Could not connect to API: {exc}")
        st.info("Make sure the backend is running: `python -m backend.main`")
        return

    col1, col2, col3 = st.columns(3)
    with col1:
        render_metric_card("Documents Indexed", metrics["documents_indexed"], "📄")
        render_metric_card("Memory Entries", metrics["memory_entries"], "🧠")
    with col2:
        render_metric_card("Repositories Connected", metrics["repositories_connected"], "💻")
        render_metric_card("Chat Sessions", metrics["chat_sessions"], "💬")
    with col3:
        render_metric_card("Meetings Processed", metrics["meetings_processed"], "📋")
        render_metric_card("Total Chunks", metrics["total_chunks"], "🔢")

    st.divider()
    st.markdown("### Quick Actions")

    qa1, qa2, qa3 = st.columns(3)
    with qa1:
        if st.button("Summarize All Documents", use_container_width=True):
            with st.spinner("Generating summary..."):
                try:
                    result = client.summarize_documents()
                    st.markdown(result.get("summary", "No summary available."))
                except Exception as exc:
                    st.error(str(exc))

    with qa2:
        if st.button("Get Pending Tasks", use_container_width=True):
            with st.spinner("Fetching tasks..."):
                try:
                    result = client.get_pending_tasks()
                    st.markdown(result.get("tasks", "No tasks found."))
                except Exception as exc:
                    st.error(str(exc))

    with qa3:
        if st.button("Generate Weekly Report", use_container_width=True):
            with st.spinner("Generating report..."):
                try:
                    report = client.generate_report("weekly")
                    st.markdown(f"### {report['title']}")
                    st.markdown(report["content"])
                except Exception as exc:
                    st.error(str(exc))

    st.divider()
    st.markdown("### Platform Architecture")
    st.info(
        "**Company Brain** uses a multi-agent LangGraph system with Gemini 2.5 Pro, "
        "Qdrant vector search, and SQLite metadata storage — all running locally."
    )
