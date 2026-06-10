"""Seed sample data into Company Brain."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import ensure_directories
from backend.database.db import SessionLocal, init_db
from backend.services.document_service import DocumentService
from backend.services.meeting_service import MeetingService
from backend.services.memory_service import MemoryService


def seed():
    ensure_directories()
    init_db()
    db = SessionLocal()

    doc_service = DocumentService()
    meet_service = MeetingService()
    mem_service = MemoryService()

    sample_doc = PROJECT_ROOT / "data" / "documents" / "sample_onboarding_guide.md"
    if sample_doc.exists():
        content = sample_doc.read_bytes()
        try:
            doc_service.upload_and_index(db, content, sample_doc.name)
            print(f"Indexed document: {sample_doc.name}")
        except Exception as exc:
            print(f"Document already indexed or error: {exc}")

    sample_meeting = PROJECT_ROOT / "data" / "meetings" / "sample_sprint_planning.txt"
    if sample_meeting.exists():
        content = sample_meeting.read_bytes()
        try:
            meet_service.upload_and_process(
                db, content, sample_meeting.name, title="Sprint Planning - June 10"
            )
            print(f"Processed meeting: {sample_meeting.name}")
        except Exception as exc:
            print(f"Meeting already processed or error: {exc}")

    try:
        mem_service.create_entry(
            db,
            title="Use FastAPI instead of Flask",
            content=(
                "The engineering team decided to use FastAPI for the new API service. "
                "Reasons: async support, automatic OpenAPI documentation, "
                "Pydantic validation, and better performance for I/O-bound workloads."
            ),
            category="decision",
            team="Engineering",
            tags="backend, framework, api",
        )
        print("Created memory entry: Use FastAPI instead of Flask")
    except Exception as exc:
        print(f"Memory entry error: {exc}")

    db.close()
    print("Seed complete!")


if __name__ == "__main__":
    seed()
