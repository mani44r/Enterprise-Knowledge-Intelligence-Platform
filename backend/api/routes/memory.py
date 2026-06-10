"""Organizational memory API routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.models.schemas import MemoryEntryCreate, MemoryEntryResponse, QueryRequest
from backend.services.memory_service import MemoryService

router = APIRouter(prefix="/memory", tags=["Memory"])


@router.post("/", response_model=MemoryEntryResponse)
def create_memory_entry(
    entry: MemoryEntryCreate,
    db: Session = Depends(get_db),
):
    return MemoryService().create_entry(
        db,
        title=entry.title,
        content=entry.content,
        category=entry.category,
        team=entry.team,
        tags=entry.tags,
        entry_date=entry.entry_date,
    )


@router.get("/", response_model=list[MemoryEntryResponse])
def list_memory_entries(
    category: str | None = None,
    db: Session = Depends(get_db),
):
    return MemoryService().list_entries(db, category=category)


@router.get("/{entry_id}", response_model=MemoryEntryResponse)
def get_memory_entry(entry_id: int, db: Session = Depends(get_db)):
    entry = MemoryService().get_entry(db, entry_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Memory entry not found")
    return entry


@router.delete("/{entry_id}")
def delete_memory_entry(entry_id: int, db: Session = Depends(get_db)):
    if not MemoryService().delete_entry(db, entry_id):
        raise HTTPException(status_code=404, detail="Memory entry not found")
    return {"message": "Memory entry deleted"}


@router.post("/query")
def query_memory(request: QueryRequest, db: Session = Depends(get_db)):
    return MemoryService().query(db, request.query)
