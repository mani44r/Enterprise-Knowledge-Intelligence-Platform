"""Streamlit Organizational Memory page."""

from datetime import datetime

import streamlit as st

from frontend.api_client import APIClient
from frontend.components.ui import render_page_header, render_source_citations


def show():
    render_page_header(
        "Organizational Memory",
        "Persistent memory for decisions, policies, and technical choices",
    )

    client = APIClient()

    tab_add, tab_browse, tab_query = st.tabs(["Add Entry", "Browse", "Query"])

    with tab_add:
        title = st.text_input("Title", placeholder="Use FastAPI instead of Flask")
        content = st.text_area(
            "Content",
            placeholder="We decided to use FastAPI because of its async support, automatic OpenAPI docs, and Pydantic integration.",
            height=150,
        )
        col1, col2 = st.columns(2)
        with col1:
            category = st.selectbox(
                "Category",
                ["decision", "policy", "technical", "team"],
            )
            team = st.text_input("Team", placeholder="Engineering")
        with col2:
            tags = st.text_input("Tags", placeholder="backend, framework, api")
            entry_date = st.date_input("Date", value=datetime.now())

        if st.button("Save to Memory", type="primary") and title and content:
            try:
                result = client.create_memory({
                    "title": title,
                    "content": content,
                    "category": category,
                    "team": team or None,
                    "tags": tags or None,
                    "entry_date": entry_date.isoformat(),
                })
                st.success(f"Saved: **{result['title']}**")
            except Exception as exc:
                st.error(str(exc))

    with tab_browse:
        category_filter = st.selectbox(
            "Filter by category",
            ["All", "decision", "policy", "technical", "team"],
        )
        try:
            entries = client.list_memory(
                category=None if category_filter == "All" else category_filter
            )
            if not entries:
                st.info("No memory entries yet.")
            for entry in entries:
                with st.expander(f"[{entry['category'].upper()}] {entry['title']}"):
                    st.markdown(entry["content"])
                    if entry.get("team"):
                        st.caption(f"Team: {entry['team']}")
                    if entry.get("tags"):
                        st.caption(f"Tags: {entry['tags']}")
                    if st.button("Delete", key=f"del_mem_{entry['id']}"):
                        client.delete_memory(entry["id"])
                        st.rerun()
        except Exception as exc:
            st.error(str(exc))

    with tab_query:
        query = st.text_input(
            "Ask about organizational memory",
            placeholder="Why was FastAPI chosen? / What are our deployment policies?",
        )
        if st.button("Search Memory", type="primary") and query:
            with st.spinner("Searching memory..."):
                try:
                    result = client.query_memory(query)
                    st.markdown(result["answer"])
                    render_source_citations(result.get("sources", []))
                except Exception as exc:
                    st.error(str(exc))
