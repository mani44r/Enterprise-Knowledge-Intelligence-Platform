"""Pydantic schemas for API request/response."""

from datetime import datetime

from pydantic import BaseModel, Field


class DocumentResponse(BaseModel):
    id: int
    filename: str
    title: str
    file_type: str
    chunk_count: int
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class RepositoryCreate(BaseModel):
    url: str = Field(..., description="GitHub repository URL")


class RepositoryResponse(BaseModel):
    id: int
    name: str
    url: str
    owner: str
    description: str | None
    language: str | None
    file_count: int
    chunk_count: int
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class MeetingResponse(BaseModel):
    id: int
    title: str
    summary: str | None
    action_items: str | None
    decisions: str | None
    chunk_count: int
    status: str
    meeting_date: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class MemoryEntryCreate(BaseModel):
    title: str
    content: str
    category: str = Field(..., description="decision, policy, technical, team")
    team: str | None = None
    tags: str | None = None
    entry_date: datetime | None = None


class MemoryEntryResponse(BaseModel):
    id: int
    title: str
    content: str
    category: str
    team: str | None
    tags: str | None
    entry_date: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatRequest(BaseModel):
    message: str
    session_id: int | None = None


class ChatResponse(BaseModel):
    session_id: int
    response: str
    agent: str
    sources: list[dict]


class ReportRequest(BaseModel):
    report_type: str = Field(
        ..., description="weekly, engineering, meeting, knowledge_summary"
    )
    title: str | None = None
    context: str | None = None


class ReportResponse(BaseModel):
    id: int
    title: str
    report_type: str
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class DashboardMetrics(BaseModel):
    documents_indexed: int
    repositories_connected: int
    meetings_processed: int
    memory_entries: int
    chat_sessions: int
    total_chunks: int


class QueryRequest(BaseModel):
    query: str
    source_type: str | None = None
