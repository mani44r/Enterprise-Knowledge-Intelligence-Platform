"""Report generation API routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.models.schemas import ReportRequest, ReportResponse
from backend.services.report_service import ReportService

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.post("/generate", response_model=ReportResponse)
def generate_report(request: ReportRequest, db: Session = Depends(get_db)):
    try:
        report = ReportService().generate(
            db,
            report_type=request.report_type,
            title=request.title,
            context=request.context,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return report


@router.get("/", response_model=list[ReportResponse])
def list_reports(db: Session = Depends(get_db)):
    return ReportService().list_reports(db)


@router.get("/{report_id}", response_model=ReportResponse)
def get_report(report_id: int, db: Session = Depends(get_db)):
    report = ReportService().get_report(db, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


@router.delete("/{report_id}")
def delete_report(report_id: int, db: Session = Depends(get_db)):
    if not ReportService().delete_report(db, report_id):
        raise HTTPException(status_code=404, detail="Report not found")
    return {"message": "Report deleted"}
