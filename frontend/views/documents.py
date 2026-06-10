"""Streamlit Documents page."""

import streamlit as st

from frontend.api_client import APIClient
from frontend.components.ui import render_page_header, render_source_citations, render_status_badge


def show():
    render_page_header(
        "Document Intelligence",
        "Upload and query PDF, DOCX, TXT, and Markdown files",
    )

    client = APIClient()

    tab_upload, tab_browse, tab_query = st.tabs(["Upload", "Browse", "Query"])

    with tab_upload:
        uploaded = st.file_uploader(
            "Upload a document",
            type=["pdf", "docx", "txt", "md"],
            help="Supported: PDF, DOCX, TXT, Markdown",
        )
        if uploaded and st.button("Upload & Index", type="primary"):
            with st.spinner("Processing document..."):
                try:
                    result = client.upload_document(
                        (uploaded.name, uploaded.getvalue(), uploaded.type)
                    )
                    st.success(
                        f"Indexed **{result['title']}** "
                        f"({result['chunk_count']} chunks)"
                    )
                except Exception as exc:
                    st.error(str(exc))

    with tab_browse:
        try:
            docs = client.list_documents()
            if not docs:
                st.info("No documents uploaded yet.")
            for doc in docs:
                col1, col2 = st.columns([4, 1])
                with col1:
                    st.markdown(
                        f"{render_status_badge(doc['status'])} **{doc['title']}** "
                        f"({doc['file_type']}) — {doc['chunk_count']} chunks"
                    )
                with col2:
                    if st.button("Delete", key=f"del_doc_{doc['id']}"):
                        client.delete_document(doc["id"])
                        st.rerun()
        except Exception as exc:
            st.error(str(exc))

    with tab_query:
        query = st.text_input(
            "Ask about your documents",
            placeholder="Explain this document / What policies exist? / Generate onboarding guide",
        )
        if st.button("Search Documents", type="primary") and query:
            with st.spinner("Searching..."):
                try:
                    result = client.query_documents(query)
                    st.markdown(result["answer"])
                    render_source_citations(result.get("sources", []))
                except Exception as exc:
                    st.error(str(exc))

        if st.button("Summarize All Documents"):
            with st.spinner("Summarizing..."):
                try:
                    result = client.summarize_documents()
                    st.markdown(result.get("summary", ""))
                except Exception as exc:
                    st.error(str(exc))
