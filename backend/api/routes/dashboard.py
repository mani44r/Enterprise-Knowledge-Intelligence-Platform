"""Dashboard metrics API."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.database.models import ChatSession, Document, Meeting, MemoryEntry, Repository
from backend.models.schemas import DashboardMetrics
from backend.vectorstore.qdrant_client import get_vector_store

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/metrics", response_model=DashboardMetrics)
def get_metrics(db: Session = Depends(get_db)):
    vector_store = get_vector_store()
    total_chunks = sum(
        vector_store.count_points(st)
        for st in ["documents", "repositories", "meetings", "memory"]
    )

    return DashboardMetrics(
        documents_indexed=db.query(Document).filter(Document.status == "indexed").count(),
        repositories_connected=db.query(Repository).filter(Repository.status == "indexed").count(),
        meetings_processed=db.query(Meeting).filter(Meeting.status == "processed").count(),
        memory_entries=db.query(MemoryEntry).count(),
        chat_sessions=db.query(ChatSession).count(),
        total_chunks=total_chunks,
    )
