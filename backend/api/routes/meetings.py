"""Meeting intelligence API routes."""

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.models.schemas import MeetingResponse, QueryRequest
from backend.services.meeting_service import MeetingService

router = APIRouter(prefix="/meetings", tags=["Meetings"])


@router.post("/upload", response_model=MeetingResponse)
async def upload_meeting(
    file: UploadFile = File(...),
    title: str = Form(None),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    content = await file.read()
    service = MeetingService()
    try:
        meeting = service.upload_and_process(db, content, file.filename, title)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Processing failed: {exc}") from exc
    return meeting


@router.get("/", response_model=list[MeetingResponse])
def list_meetings(db: Session = Depends(get_db)):
    return MeetingService().list_meetings(db)


@router.get("/{meeting_id}", response_model=MeetingResponse)
def get_meeting(meeting_id: int, db: Session = Depends(get_db)):
    meeting = MeetingService().get_meeting(db, meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return meeting


@router.delete("/{meeting_id}")
def delete_meeting(meeting_id: int, db: Session = Depends(get_db)):
    if not MeetingService().delete_meeting(db, meeting_id):
        raise HTTPException(status_code=404, detail="Meeting not found")
    return {"message": "Meeting deleted"}


@router.post("/query")
def query_meetings(request: QueryRequest, db: Session = Depends(get_db)):
    return MeetingService().query(db, request.query)


@router.get("/actions/pending")
def get_pending_tasks(db: Session = Depends(get_db)):
    tasks = MeetingService().get_pending_tasks(db)
    return {"tasks": tasks}


@router.get("/decisions/all")
def get_all_decisions(db: Session = Depends(get_db)):
    decisions = MeetingService().get_all_decisions(db)
    return {"decisions": decisions}
