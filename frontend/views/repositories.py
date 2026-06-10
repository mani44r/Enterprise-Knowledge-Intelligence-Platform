"""Streamlit Repositories page."""

import streamlit as st

from frontend.api_client import APIClient
from frontend.components.ui import render_page_header, render_source_citations, render_status_badge


def show():
    render_page_header(
        "GitHub Intelligence",
        "Connect repositories for code understanding and architecture analysis",
    )

    client = APIClient()

    tab_connect, tab_browse, tab_query = st.tabs(["Connect", "Browse", "Query"])

    with tab_connect:
        url = st.text_input(
            "GitHub Repository URL",
            placeholder="https://github.com/owner/repo",
        )
        if st.button("Connect & Index", type="primary") and url:
            with st.spinner("Cloning and indexing repository..."):
                try:
                    result = client.connect_repository(url)
                    st.success(
                        f"Indexed **{result['name']}** — "
                        f"{result['file_count']} files, {result['chunk_count']} chunks"
                    )
                except Exception as exc:
                    st.error(str(exc))

    with tab_browse:
        try:
            repos = client.list_repositories()
            if not repos:
                st.info("No repositories connected yet.")
            for repo in repos:
                col1, col2, col3 = st.columns([3, 1, 1])
                with col1:
                    st.markdown(
                        f"{render_status_badge(repo['status'])} **{repo['owner']}/{repo['name']}** "
                        f"({repo.get('language', 'N/A')}) — "
                        f"{repo['file_count']} files, {repo['chunk_count']} chunks"
                    )
                    if repo.get("description"):
                        st.caption(repo["description"])
                with col2:
                    if st.button("Structure", key=f"struct_{repo['id']}"):
                        with st.spinner("Analyzing..."):
                            result = client.explain_structure(repo["id"])
                            st.markdown(result.get("explanation", ""))
                with col3:
                    if st.button("Delete", key=f"del_repo_{repo['id']}"):
                        client.delete_repository(repo["id"])
                        st.rerun()
        except Exception as exc:
            st.error(str(exc))

    with tab_query:
        query = st.text_input(
            "Ask about code",
            placeholder="Explain authentication flow / Which files handle login? / Explain project structure",
        )
        if st.button("Search Codebase", type="primary") and query:
            with st.spinner("Analyzing code..."):
                try:
                    result = client.query_repositories(query)
                    st.markdown(result["answer"])
                    render_source_citations(result.get("sources", []))
                except Exception as exc:
                    st.error(str(exc))
