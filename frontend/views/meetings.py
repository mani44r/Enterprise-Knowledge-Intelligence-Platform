"""Streamlit Meetings page."""

import streamlit as st

from frontend.api_client import APIClient
from frontend.components.ui import render_page_header, render_source_citations, render_status_badge


def show():
    render_page_header(
        "Meeting Intelligence",
        "Upload transcripts for summarization, action items, and decision extraction",
    )

    client = APIClient()

    tab_upload, tab_browse, tab_query = st.tabs(["Upload", "Browse", "Query"])

    with tab_upload:
        uploaded = st.file_uploader(
            "Upload meeting transcript",
            type=["txt", "md", "docx"],
        )
        title = st.text_input("Meeting Title (optional)")
        if uploaded and st.button("Upload & Process", type="primary"):
            with st.spinner("Processing meeting..."):
                try:
                    result = client.upload_meeting(
                        (uploaded.name, uploaded.getvalue(), uploaded.type),
                        title=title or None,
                    )
                    st.success(f"Processed **{result['title']}**")
                    if result.get("summary"):
                        st.markdown("**Summary:**")
                        st.markdown(result["summary"])
                    if result.get("action_items"):
                        st.markdown("**Action Items:**")
                        st.markdown(result["action_items"])
                    if result.get("decisions"):
                        st.markdown("**Decisions:**")
                        st.markdown(result["decisions"])
                except Exception as exc:
                    st.error(str(exc))

    with tab_browse:
        try:
            meetings = client.list_meetings()
            if not meetings:
                st.info("No meetings uploaded yet.")
            for meeting in meetings:
                with st.expander(
                    f"{render_status_badge(meeting['status'])} {meeting['title']}"
                ):
                    if meeting.get("summary"):
                        st.markdown("**Summary:**")
                        st.markdown(meeting["summary"])
                    if meeting.get("action_items"):
                        st.markdown("**Action Items:**")
                        st.markdown(meeting["action_items"])
                    if meeting.get("decisions"):
                        st.markdown("**Decisions:**")
                        st.markdown(meeting["decisions"])
                    if st.button("Delete", key=f"del_meet_{meeting['id']}"):
                        client.delete_meeting(meeting["id"])
                        st.rerun()
        except Exception as exc:
            st.error(str(exc))

    with tab_query:
        col1, col2 = st.columns(2)
        with col1:
            if st.button("What tasks are pending?", use_container_width=True):
                with st.spinner("Fetching..."):
                    try:
                        result = client.get_pending_tasks()
                        st.markdown(result.get("tasks", ""))
                    except Exception as exc:
                        st.error(str(exc))
        with col2:
            if st.button("What was decided?", use_container_width=True):
                with st.spinner("Fetching..."):
                    try:
                        result = client.get_all_decisions()
                        st.markdown(result.get("decisions", ""))
                    except Exception as exc:
                        st.error(str(exc))

        query = st.text_input(
            "Ask about meetings",
            placeholder="Summarize the sprint / What was discussed about deployment?",
        )
        if st.button("Search Meetings", type="primary") and query:
            with st.spinner("Searching..."):
                try:
                    result = client.query_meetings(query)
                    st.markdown(result["answer"])
                    render_source_citations(result.get("sources", []))
                except Exception as exc:
                    st.error(str(exc))
