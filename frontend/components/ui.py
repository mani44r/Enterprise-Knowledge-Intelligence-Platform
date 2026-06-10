"""Shared Streamlit UI components."""

import streamlit as st


def render_page_header(title: str, subtitle: str = ""):
    st.markdown(f"## {title}")
    if subtitle:
        st.caption(subtitle)
    st.divider()


def render_metric_card(label: str, value, icon: str = ""):
    st.metric(label=f"{icon} {label}" if icon else label, value=value)


def render_source_citations(sources: list[dict]):
    if not sources:
        return
    with st.expander("Sources", expanded=False):
        for i, src in enumerate(sources, 1):
            filename = src.get("filename") or src.get("title") or "Unknown"
            st.markdown(
                f"**{i}.** [{src.get('source_type', 'unknown')}] "
                f"{filename} (score: {src.get('score', 'N/A')})"
            )
            if src.get("snippet"):
                st.caption(src["snippet"])


def render_status_badge(status: str) -> str:
    if status == "indexed" or status == "processed":
        return "✅"
    if status.startswith("error"):
        return "❌"
    return "⏳"
