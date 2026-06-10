"""Meeting transcript processing service."""

from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database.models import Meeting
from backend.rag.chunker import chunk_text
from backend.rag.document_loader import extract_text_from_file
from backend.rag.embeddings import get_embedding_service
from backend.rag.llm import get_llm_service
from backend.rag.retriever import Retriever
from backend.vectorstore.qdrant_client import get_vector_store


class MeetingService:
    ALLOWED_EXTENSIONS = {".txt", ".md", ".markdown", ".docx"}

    def __init__(self) -> None:
        self.settings = get_settings()
        self.embeddings = get_embedding_service()
        self.vector_store = get_vector_store()
        self.retriever = Retriever()
        self.llm = get_llm_service()

    def upload_and_process(
        self,
        db: Session,
        file_content: bytes,
        filename: str,
        title: str | None = None,
    ) -> Meeting:
        ext = Path(filename).suffix.lower()
        if ext not in self.ALLOWED_EXTENSIONS:
            raise ValueError(f"Unsupported file type: {ext}")

        upload_path = Path(self.settings.meetings_dir) / filename
        upload_path.write_bytes(file_content)

        meeting = Meeting(
            title=title or Path(filename).stem,
            file_path=str(upload_path),
            status="processing",
        )
        db.add(meeting)
        db.commit()
        db.refresh(meeting)

        try:
            text = extract_text_from_file(str(upload_path), ext.lstrip("."))
            meeting.summary = self._generate_summary(text)
            meeting.action_items = self._extract_action_items(text)
            meeting.decisions = self._extract_decisions(text)

            chunks = chunk_text(
                text,
                chunk_size=self.settings.chunk_size,
                chunk_overlap=self.settings.chunk_overlap,
                metadata={"title": meeting.title, "filename": filename},
            )
            for chunk in chunks:
                chunk["source_id"] = meeting.id

            if chunks:
                texts = [c["text"] for c in chunks]
                embeddings = self.embeddings.embed_batch(texts)
                self.vector_store.upsert_chunks("meetings", chunks, embeddings)

            meeting.chunk_count = len(chunks)
            meeting.status = "processed"
        except Exception as exc:
            meeting.status = f"error: {exc}"
            raise
        finally:
            db.commit()
            db.refresh(meeting)

        return meeting

    def _generate_summary(self, text: str) -> str:
        return self.llm.generate(
            f"Summarize this meeting transcript concisely:\n\n{text[:8000]}",
            system_instruction=(
                "Summarize meetings with key topics, participants mentioned, "
                "and main outcomes."
            ),
        )

    def _extract_action_items(self, text: str) -> str:
        return self.llm.generate(
            f"Extract all action items from this meeting. "
            f"Format as a numbered list with assignee if mentioned:\n\n{text[:8000]}",
            system_instruction="Extract actionable tasks from meeting transcripts.",
        )

    def _extract_decisions(self, text: str) -> str:
        return self.llm.generate(
            f"Extract all decisions made in this meeting:\n\n{text[:8000]}",
            system_instruction="Extract key decisions and their rationale from meetings.",
        )

    def list_meetings(self, db: Session) -> list[Meeting]:
        return db.query(Meeting).order_by(Meeting.created_at.desc()).all()

    def get_meeting(self, db: Session, meeting_id: int) -> Meeting | None:
        return db.query(Meeting).filter(Meeting.id == meeting_id).first()

    def delete_meeting(self, db: Session, meeting_id: int) -> bool:
        meeting = self.get_meeting(db, meeting_id)
        if not meeting:
            return False
        self.vector_store.delete_by_source("meetings", meeting_id)
        Path(meeting.file_path).unlink(missing_ok=True)
        db.delete(meeting)
        db.commit()
        return True

    def query(self, db: Session, query: str, meeting_id: int | None = None) -> dict:
        results = self.retriever.retrieve(
            query, source_type="meetings", source_id=meeting_id
        )
        context = self.retriever.format_context(results)
        answer = self.llm.generate_with_context(
            query,
            context,
            system_instruction=(
                "You are a meeting intelligence assistant. "
                "Answer questions about meetings, decisions, and action items."
            ),
        )
        return {"answer": answer, "sources": self.retriever.get_sources(results)}

    def get_pending_tasks(self, db: Session) -> str:
        meetings = self.list_meetings(db)
        all_actions: list[str] = []
        for m in meetings:
            if m.action_items:
                all_actions.append(f"## {m.title}\n{m.action_items}")

        if not all_actions:
            return "No action items found across meetings."

        return self.llm.generate(
            "Consolidate and list all pending tasks from these meeting action items:\n\n"
            + "\n\n".join(all_actions),
            system_instruction="Identify pending and incomplete tasks from meeting notes.",
        )

    def get_all_decisions(self, db: Session) -> str:
        meetings = self.list_meetings(db)
        all_decisions: list[str] = []
        for m in meetings:
            if m.decisions:
                all_decisions.append(f"## {m.title}\n{m.decisions}")

        if not all_decisions:
            return "No decisions recorded across meetings."

        return "\n\n".join(all_decisions)
