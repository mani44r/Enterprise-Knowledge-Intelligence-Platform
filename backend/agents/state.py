"""LangGraph agent state definition."""

from typing import Annotated, TypedDict

from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    query: str
    intent: str
    agent: str
    context: str
    sources: list[dict]
    response: str
    session_id: int | None
