"""Company Chat service with multi-agent orchestration."""

import json

from sqlalchemy.orm import Session

from backend.agents.graph import build_agent_graph
from backend.database.models import ChatMessage, ChatSession


class ChatService:
    def create_session(self, db: Session, title: str = "New Chat") -> ChatSession:
        session = ChatSession(title=title)
        db.add(session)
        db.commit()
        db.refresh(session)
        return session

    def get_session(self, db: Session, session_id: int) -> ChatSession | None:
        return db.query(ChatSession).filter(ChatSession.id == session_id).first()

    def list_sessions(self, db: Session) -> list[ChatSession]:
        return db.query(ChatSession).order_by(ChatSession.updated_at.desc()).all()

    def get_messages(self, db: Session, session_id: int) -> list[ChatMessage]:
        return (
            db.query(ChatMessage)
            .filter(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.asc())
            .all()
        )

    def chat(self, db: Session, message: str, session_id: int | None = None) -> dict:
        if session_id:
            session = self.get_session(db, session_id)
            if not session:
                session = self.create_session(db, title=message[:80])
        else:
            session = self.create_session(db, title=message[:80])

        user_msg = ChatMessage(
            session_id=session.id,
            role="user",
            content=message,
        )
        db.add(user_msg)
        db.commit()

        graph = build_agent_graph(db)
        result = graph.invoke(
            {
                "messages": [],
                "query": message,
                "intent": "",
                "agent": "",
                "context": "",
                "sources": [],
                "response": "",
                "session_id": session.id,
            }
        )

        sources = result.get("sources", [])
        assistant_msg = ChatMessage(
            session_id=session.id,
            role="assistant",
            content=result["response"],
            agent=result.get("agent", "general"),
            sources=json.dumps(sources) if sources else None,
        )
        db.add(assistant_msg)
        db.commit()

        return {
            "session_id": session.id,
            "response": result["response"],
            "agent": result.get("agent", "general"),
            "sources": sources,
        }

    def delete_session(self, db: Session, session_id: int) -> bool:
        session = self.get_session(db, session_id)
        if not session:
            return False
        db.delete(session)
        db.commit()
        return True
