"""Organizational memory service."""

from datetime import datetime

from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database.models import MemoryEntry
from backend.rag.chunker import chunk_text
from backend.rag.embeddings import get_embedding_service
from backend.rag.llm import get_llm_service
from backend.rag.retriever import Retriever
from backend.vectorstore.qdrant_client import get_vector_store


class MemoryService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.embeddings = get_embedding_service()
        self.vector_store = get_vector_store()
        self.retriever = Retriever()
        self.llm = get_llm_service()

    def create_entry(
        self,
        db: Session,
        title: str,
        content: str,
        category: str,
        team: str | None = None,
        tags: str | None = None,
        entry_date: datetime | None = None,
    ) -> MemoryEntry:
        entry = MemoryEntry(
            title=title,
            content=content,
            category=category,
            team=team,
            tags=tags,
            entry_date=entry_date or datetime.utcnow(),
        )
        db.add(entry)
        db.commit()
        db.refresh(entry)

        memory_text = f"Title: {title}\nCategory: {category}\nTeam: {team or 'N/A'}\n\n{content}"
        chunks = chunk_text(
            memory_text,
            metadata={
                "title": title,
                "category": category,
                "team": team or "",
                "tags": tags or "",
            },
        )
        for chunk in chunks:
            chunk["source_id"] = entry.id

        if chunks:
            texts = [c["text"] for c in chunks]
            embeddings = self.embeddings.embed_batch(texts)
            self.vector_store.upsert_chunks("memory", chunks, embeddings)

        return entry

    def list_entries(self, db: Session, category: str | None = None) -> list[MemoryEntry]:
        query = db.query(MemoryEntry)
        if category:
            query = query.filter(MemoryEntry.category == category)
        return query.order_by(MemoryEntry.created_at.desc()).all()

    def get_entry(self, db: Session, entry_id: int) -> MemoryEntry | None:
        return db.query(MemoryEntry).filter(MemoryEntry.id == entry_id).first()

    def delete_entry(self, db: Session, entry_id: int) -> bool:
        entry = self.get_entry(db, entry_id)
        if not entry:
            return False
        self.vector_store.delete_by_source("memory", entry_id)
        db.delete(entry)
        db.commit()
        return True

    def query(self, db: Session, query: str) -> dict:
        results = self.retriever.retrieve(query, source_type="memory")
        context = self.retriever.format_context(results)
        answer = self.llm.generate_with_context(
            query,
            context,
            system_instruction=(
                "You are the organizational memory assistant. "
                "Recall past decisions, policies, and technical choices accurately."
            ),
        )
        return {"answer": answer, "sources": self.retriever.get_sources(results)}

    def search_by_category(self, db: Session, category: str) -> list[MemoryEntry]:
        return self.list_entries(db, category=category)
