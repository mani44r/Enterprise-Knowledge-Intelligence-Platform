"""LangGraph agent node implementations."""

import json
import re

from sqlalchemy.orm import Session

from backend.agents.state import AgentState
from backend.rag.llm import get_llm_service
from backend.rag.retriever import Retriever
from backend.services.document_service import DocumentService
from backend.services.github_service import GitHubService
from backend.services.meeting_service import MeetingService
from backend.services.memory_service import MemoryService
from backend.services.report_service import ReportService


class AgentNodes:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.llm = get_llm_service()
        self.retriever = Retriever()
        self.document_service = DocumentService()
        self.github_service = GitHubService()
        self.meeting_service = MeetingService()
        self.memory_service = MemoryService()
        self.report_service = ReportService()

    def supervisor(self, state: AgentState) -> AgentState:
        query = state["query"]
        classification_prompt = f"""Classify this user query into exactly ONE category.

Categories:
- research: Questions about company documents, policies, general knowledge search
- code: Questions about code, repositories, architecture, authentication, dependencies
- meeting: Questions about meetings, decisions, action items, sprint summaries
- memory: Questions about past decisions, why choices were made, organizational memory
- report: Requests to generate reports (weekly, engineering, meeting, knowledge summary)
- general: General conversation or unclear intent

User query: {query}

Respond with ONLY the category name, nothing else."""

        intent = self.llm.generate(classification_prompt, temperature=0.0).strip().lower()
        intent = re.sub(r"[^a-z_]", "", intent)

        valid = {"research", "code", "meeting", "memory", "report", "general"}
        if intent not in valid:
            intent = "general"

        return {**state, "intent": intent, "agent": "supervisor"}

    def research_agent(self, state: AgentState) -> AgentState:
        query = state["query"]
        results = self.retriever.retrieve(query, source_type="documents")
        if len(results) < 3:
            extra = self.retriever.retrieve(query)
            seen = {r["text"][:100] for r in results}
            for r in extra:
                if r["text"][:100] not in seen:
                    results.append(r)
                    seen.add(r["text"][:100])

        context = self.retriever.format_context(results)
        response = self.llm.generate_with_context(
            query,
            context,
            system_instruction=(
                "You are the Research Agent for Company Brain. "
                "Search and synthesize information from company documents."
            ),
        )
        return {
            **state,
            "agent": "research",
            "context": context,
            "sources": self.retriever.get_sources(results),
            "response": response,
        }

    def code_agent(self, state: AgentState) -> AgentState:
        query = state["query"]
        results = self.retriever.retrieve(query, source_type="repositories")
        context = self.retriever.format_context(results)

        if "structure" in query.lower() or "folder" in query.lower():
            repos = self.github_service.list_repositories(self.db)
            if repos:
                structure = self.github_service.explain_structure(self.db, repos[0].id)
                context += f"\n\nProject Structure:\n{structure}"

        response = self.llm.generate_with_context(
            query,
            context,
            system_instruction=(
                "You are the Code Agent for Company Brain. "
                "Analyze repositories, explain code, architecture, and dependencies."
            ),
        )
        return {
            **state,
            "agent": "code",
            "context": context,
            "sources": self.retriever.get_sources(results),
            "response": response,
        }

    def meeting_agent(self, state: AgentState) -> AgentState:
        query = state["query"]
        query_lower = query.lower()

        if "pending" in query_lower or "task" in query_lower or "action" in query_lower:
            response = self.meeting_service.get_pending_tasks(self.db)
            return {**state, "agent": "meeting", "context": "", "sources": [], "response": response}

        if "decided" in query_lower or "decision" in query_lower:
            response = self.meeting_service.get_all_decisions(self.db)
            return {**state, "agent": "meeting", "context": "", "sources": [], "response": response}

        results = self.retriever.retrieve(query, source_type="meetings")
        context = self.retriever.format_context(results)
        response = self.llm.generate_with_context(
            query,
            context,
            system_instruction=(
                "You are the Meeting Agent for Company Brain. "
                "Analyze meetings, extract insights, decisions, and action items."
            ),
        )
        return {
            **state,
            "agent": "meeting",
            "context": context,
            "sources": self.retriever.get_sources(results),
            "response": response,
        }

    def memory_agent(self, state: AgentState) -> AgentState:
        query = state["query"]
        result = self.memory_service.query(self.db, query)
        return {
            **state,
            "agent": "memory",
            "context": "",
            "sources": result["sources"],
            "response": result["answer"],
        }

    def report_agent(self, state: AgentState) -> AgentState:
        query = state["query"]
        query_lower = query.lower()

        report_type = "weekly"
        if "engineering" in query_lower:
            report_type = "engineering"
        elif "meeting" in query_lower:
            report_type = "meeting"
        elif "knowledge" in query_lower or "summary" in query_lower:
            report_type = "knowledge_summary"

        report = self.report_service.generate(self.db, report_type)
        return {
            **state,
            "agent": "report",
            "context": "",
            "sources": [{"report_id": report.id, "title": report.title}],
            "response": report.content,
        }

    def general_agent(self, state: AgentState) -> AgentState:
        query = state["query"]
        results = self.retriever.retrieve(query)
        context = self.retriever.format_context(results)
        response = self.llm.generate_with_context(
            query,
            context,
            system_instruction=(
                "You are Company Brain, an AI operating system for enterprise knowledge. "
                "Help users with documents, code, meetings, and organizational memory."
            ),
        )
        return {
            **state,
            "agent": "general",
            "context": context,
            "sources": self.retriever.get_sources(results),
            "response": response,
        }


def route_to_agent(state: AgentState) -> str:
    intent = state.get("intent", "general")
    routing = {
        "research": "research_agent",
        "code": "code_agent",
        "meeting": "meeting_agent",
        "memory": "memory_agent",
        "report": "report_agent",
        "general": "general_agent",
    }
    return routing.get(intent, "general_agent")
