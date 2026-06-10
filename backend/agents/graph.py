"""LangGraph multi-agent orchestration graph."""

from langgraph.graph import END, StateGraph

from backend.agents.nodes import AgentNodes, route_to_agent
from backend.agents.state import AgentState


def build_agent_graph(db):
    nodes = AgentNodes(db)

    graph = StateGraph(AgentState)

    graph.add_node("supervisor", nodes.supervisor)
    graph.add_node("research_agent", nodes.research_agent)
    graph.add_node("code_agent", nodes.code_agent)
    graph.add_node("meeting_agent", nodes.meeting_agent)
    graph.add_node("memory_agent", nodes.memory_agent)
    graph.add_node("report_agent", nodes.report_agent)
    graph.add_node("general_agent", nodes.general_agent)

    graph.set_entry_point("supervisor")

    graph.add_conditional_edges(
        "supervisor",
        route_to_agent,
        {
            "research_agent": "research_agent",
            "code_agent": "code_agent",
            "meeting_agent": "meeting_agent",
            "memory_agent": "memory_agent",
            "report_agent": "report_agent",
            "general_agent": "general_agent",
        },
    )

    for agent in [
        "research_agent",
        "code_agent",
        "meeting_agent",
        "memory_agent",
        "report_agent",
        "general_agent",
    ]:
        graph.add_edge(agent, END)

    return graph.compile()
