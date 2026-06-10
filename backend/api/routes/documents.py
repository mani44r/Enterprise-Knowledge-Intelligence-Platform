"""Document management API routes."""

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.models.schemas import DocumentResponse, QueryRequest
from backend.services.document_service import DocumentService

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    content = await file.read()
    try:
        service = DocumentService()
        doc = service.upload_and_index(db, content, file.filename)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        msg = str(exc)
        if any(x in msg for x in ("401", "UNAUTHENTICATED", "API_KEY_INVALID", "API key not valid", "AQ.")):
            raise HTTPException(
                status_code=400,
                detail=(
                    "Invalid Gemini API key. Get a free key from https://aistudio.google.com/apikey "
                    "— it must start with AIza... Update GOOGLE_API_KEY in .env and restart the backend."
                ),
            ) from exc
        raise HTTPException(status_code=500, detail=f"Indexing failed: {msg[:300]}") from exc
    return doc


@router.get("/", response_model=list[DocumentResponse])
def list_documents(db: Session = Depends(get_db)):
    return DocumentService().list_documents(db)


@router.get("/{doc_id}", response_model=DocumentResponse)
def get_document(doc_id: int, db: Session = Depends(get_db)):
    doc = DocumentService().get_document(db, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.delete("/{doc_id}")
def delete_document(doc_id: int, db: Session = Depends(get_db)):
    if not DocumentService().delete_document(db, doc_id):
        raise HTTPException(status_code=404, detail="Document not found")
    return {"message": "Document deleted"}


@router.post("/query")
def query_documents(request: QueryRequest, db: Session = Depends(get_db)):
    return DocumentService().query(db, request.query)


@router.post("/summarize-all")
def summarize_all_documents(db: Session = Depends(get_db)):
    summary = DocumentService().summarize_all(db)
    return {"summary": summary}
