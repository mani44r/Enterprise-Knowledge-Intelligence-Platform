"""Streamlit Company Chat page."""

import json

import streamlit as st

from frontend.api_client import APIClient
from frontend.components.ui import render_page_header, render_source_citations


def show():
    render_page_header(
        "Company Chat",
        "ChatGPT-like interface powered by multi-agent LangGraph reasoning",
    )

    client = APIClient()

    if "chat_session_id" not in st.session_state:
        st.session_state.chat_session_id = None
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []

    with st.sidebar:
        st.markdown("### Chat Sessions")
        if st.button("New Chat", use_container_width=True):
            st.session_state.chat_session_id = None
            st.session_state.chat_messages = []
            st.rerun()

        try:
            sessions = client.list_chat_sessions()
            for session in sessions[:10]:
                if st.button(
                    session["title"][:40],
                    key=f"session_{session['id']}",
                    use_container_width=True,
                ):
                    st.session_state.chat_session_id = session["id"]
                    messages = client.get_chat_messages(session["id"])
                    st.session_state.chat_messages = messages
                    st.rerun()
        except Exception:
            st.caption("No sessions yet")

    for msg in st.session_state.chat_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("agent") and msg["role"] == "assistant":
                st.caption(f"Agent: {msg['agent']}")
            if msg.get("sources"):
                sources = json.loads(msg["sources"]) if isinstance(msg["sources"], str) else msg["sources"]
                render_source_citations(sources)

    if prompt := st.chat_input("Ask Company Brain anything..."):
        st.session_state.chat_messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    result = client.send_chat(prompt, st.session_state.chat_session_id)
                    st.session_state.chat_session_id = result["session_id"]
                    st.markdown(result["response"])
                    st.caption(f"Agent: {result['agent']}")
                    render_source_citations(result.get("sources", []))
                    st.session_state.chat_messages.append({
                        "role": "assistant",
                        "content": result["response"],
                        "agent": result["agent"],
                        "sources": json.dumps(result.get("sources", [])),
                    })
                except Exception as exc:
                    st.error(f"Error: {exc}")
