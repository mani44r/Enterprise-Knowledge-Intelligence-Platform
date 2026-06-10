"""Report generation service."""

from datetime import datetime

from sqlalchemy.orm import Session

from backend.database.models import Document, Meeting, MemoryEntry, Report, Repository
from backend.rag.llm import get_llm_service
from backend.rag.retriever import Retriever


class ReportService:
    REPORT_PROMPTS = {
        "weekly": (
            "Generate a comprehensive weekly company report covering: "
            "recent documents, meeting outcomes, engineering progress, "
            "key decisions, and pending action items."
        ),
        "engineering": (
            "Generate an engineering report covering: "
            "repository status, technical decisions, architecture insights, "
            "code quality observations, and recommended next steps."
        ),
        "meeting": (
            "Generate a meeting summary report covering: "
            "all recent meetings, decisions made, action items, "
            "and team insights."
        ),
        "knowledge_summary": (
            "Generate a knowledge summary report covering: "
            "all indexed documents, organizational memory, "
            "policies, and key company knowledge."
        ),
    }

    def __init__(self) -> None:
        self.llm = get_llm_service()
        self.retriever = Retriever()

    def generate(
        self,
        db: Session,
        report_type: str,
        title: str | None = None,
        context: str | None = None,
    ) -> Report:
        if report_type not in self.REPORT_PROMPTS:
            raise ValueError(f"Unknown report type: {report_type}")

        gathered_context = context or self._gather_context(db, report_type)
        prompt = f"{self.REPORT_PROMPTS[report_type]}\n\nContext:\n{gathered_context}"

        content = self.llm.generate(
            prompt,
            system_instruction=(
                "You are generating professional company reports. "
                "Use clear headings, bullet points, and actionable insights."
            ),
            temperature=0.4,
        )

        report = Report(
            title=title or f"{report_type.replace('_', ' ').title()} Report - {datetime.utcnow():%Y-%m-%d}",
            report_type=report_type,
            content=content,
        )
        db.add(report)
        db.commit()
        db.refresh(report)
        return report

    def _gather_context(self, db: Session, report_type: str) -> str:
        parts: list[str] = []

        if report_type in ("weekly", "knowledge_summary", "meeting"):
            docs = db.query(Document).filter(Document.status == "indexed").all()
            if docs:
                parts.append("## Documents")
                for d in docs:
                    parts.append(f"- {d.title} ({d.chunk_count} chunks)")

            meetings = db.query(Meeting).filter(Meeting.status == "processed").all()
            if meetings:
                parts.append("\n## Meetings")
                for m in meetings:
                    parts.append(f"### {m.title}")
                    if m.summary:
                        parts.append(m.summary[:500])
                    if m.decisions:
                        parts.append(f"Decisions: {m.decisions[:300]}")
                    if m.action_items:
                        parts.append(f"Actions: {m.action_items[:300]}")

        if report_type in ("weekly", "engineering"):
            repos = db.query(Repository).filter(Repository.status == "indexed").all()
            if repos:
                parts.append("\n## Repositories")
                for r in repos:
                    parts.append(
                        f"- {r.name} ({r.language}, {r.file_count} files, {r.chunk_count} chunks)"
                    )

        if report_type in ("weekly", "knowledge_summary", "engineering"):
            memories = db.query(MemoryEntry).all()
            if memories:
                parts.append("\n## Organizational Memory")
                for mem in memories:
                    parts.append(f"### [{mem.category}] {mem.title}")
                    parts.append(mem.content[:300])

        return "\n".join(parts) if parts else "No data available yet."

    def list_reports(self, db: Session) -> list[Report]:
        return db.query(Report).order_by(Report.created_at.desc()).all()

    def get_report(self, db: Session, report_id: int) -> Report | None:
        return db.query(Report).filter(Report.id == report_id).first()

    def delete_report(self, db: Session, report_id: int) -> bool:
        report = self.get_report(db, report_id)
        if not report:
            return False
        db.delete(report)
        db.commit()
        return True
