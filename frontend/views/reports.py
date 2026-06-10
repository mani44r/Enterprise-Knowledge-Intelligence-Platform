"""Streamlit Reports page."""

import streamlit as st

from frontend.api_client import APIClient
from frontend.components.ui import render_page_header


def show():
    render_page_header(
        "Report Generation",
        "Generate weekly, engineering, meeting, and knowledge summary reports",
    )

    client = APIClient()

    tab_generate, tab_history = st.tabs(["Generate", "History"])

    with tab_generate:
        report_type = st.selectbox(
            "Report Type",
            [
                ("weekly", "Weekly Report"),
                ("engineering", "Engineering Report"),
                ("meeting", "Meeting Report"),
                ("knowledge_summary", "Knowledge Summary"),
            ],
            format_func=lambda x: x[1],
        )
        custom_title = st.text_input("Custom Title (optional)")

        if st.button("Generate Report", type="primary"):
            with st.spinner("Generating report... This may take a minute."):
                try:
                    report = client.generate_report(
                        report_type[0],
                        title=custom_title or None,
                    )
                    st.markdown(f"### {report['title']}")
                    st.markdown(report["content"])
                except Exception as exc:
                    st.error(str(exc))

    with tab_history:
        try:
            reports = client.list_reports()
            if not reports:
                st.info("No reports generated yet.")
            for report in reports:
                with st.expander(f"[{report['report_type']}] {report['title']}"):
                    st.markdown(report["content"])
                    if st.button("Delete", key=f"del_report_{report['id']}"):
                        client.delete_report(report["id"])
                        st.rerun()
        except Exception as exc:
            st.error(str(exc))
