"""Document text extraction."""

from pathlib import Path

import markdown
from docx import Document as DocxDocument
from pypdf import PdfReader


def extract_text_from_file(file_path: str, file_type: str) -> str:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    ext = file_type.lower().lstrip(".")

    if ext == "pdf":
        return _extract_pdf(path)
    if ext == "docx":
        return _extract_docx(path)
    if ext in ("txt", "md", "markdown"):
        return _extract_text(path, ext)
    raise ValueError(f"Unsupported file type: {file_type}")


def _extract_pdf(path: Path) -> str:
    reader = PdfReader(str(path))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n\n".join(pages)


def _extract_docx(path: Path) -> str:
    doc = DocxDocument(str(path))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    return "\n\n".join(paragraphs)


def _extract_text(path: Path, ext: str) -> str:
    text = path.read_text(encoding="utf-8", errors="ignore")
    if ext in ("md", "markdown"):
        return markdown.markdown(text)
    return text
