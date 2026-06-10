"""Document ingestion and query service."""

from pathlib import Path

from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database.models import Document
from backend.rag.chunker import chunk_text
from backend.rag.document_loader import extract_text_from_file
from backend.rag.embeddings import get_embedding_service
from backend.rag.llm import get_llm_service
from backend.rag.retriever import Retriever
from backend.vectorstore.qdrant_client import get_vector_store


class DocumentService:
    ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md", ".markdown"}

    def __init__(self) -> None:
        self.settings = get_settings()
        self._embeddings = None
        self._vector_store = None
        self._retriever = None
        self._llm = None

    @property
    def embeddings(self):
        if self._embeddings is None:
            self._embeddings = get_embedding_service()
        return self._embeddings

    @property
    def vector_store(self):
        if self._vector_store is None:
            self._vector_store = get_vector_store()
        return self._vector_store

    @property
    def retriever(self):
        if self._retriever is None:
            self._retriever = Retriever()
        return self._retriever

    @property
    def llm(self):
        if self._llm is None:
            self._llm = get_llm_service()
        return self._llm

    def upload_and_index(self, db: Session, file_content: bytes, filename: str) -> Document:
        ext = Path(filename).suffix.lower()
        if ext not in self.ALLOWED_EXTENSIONS:
            raise ValueError(f"Unsupported file type: {ext}")

        upload_path = Path(self.settings.upload_dir) / filename
        upload_path.write_bytes(file_content)

        doc = Document(
            filename=filename,
            file_path=str(upload_path),
            file_type=ext.lstrip("."),
            title=Path(filename).stem,
            status="processing",
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)

        try:
            text = extract_text_from_file(str(upload_path), ext.lstrip("."))
            chunks = chunk_text(
                text,
                chunk_size=self.settings.chunk_size,
                chunk_overlap=self.settings.chunk_overlap,
                metadata={"filename": filename, "title": doc.title},
            )

            for chunk in chunks:
                chunk["source_id"] = doc.id

            if chunks:
                texts = [c["text"] for c in chunks]
                embeddings = self.embeddings.embed_batch(texts)
                self.vector_store.upsert_chunks("documents", chunks, embeddings)

            doc.chunk_count = len(chunks)
            doc.status = "indexed"
        except Exception as exc:
            doc.status = f"error: {exc}"
            raise
        finally:
            db.commit()
            db.refresh(doc)

        return doc

    def list_documents(self, db: Session) -> list[Document]:
        return db.query(Document).order_by(Document.created_at.desc()).all()

    def get_document(self, db: Session, doc_id: int) -> Document | None:
        return db.query(Document).filter(Document.id == doc_id).first()

    def delete_document(self, db: Session, doc_id: int) -> bool:
        doc = self.get_document(db, doc_id)
        if not doc:
            return False
        self.vector_store.delete_by_source("documents", doc_id)
        Path(doc.file_path).unlink(missing_ok=True)
        db.delete(doc)
        db.commit()
        return True

    def query(self, db: Session, query: str, doc_id: int | None = None) -> dict:
        results = self.retriever.retrieve(
            query, source_type="documents", source_id=doc_id
        )
        context = self.retriever.format_context(results)
        answer = self.llm.generate_with_context(
            query,
            context,
            system_instruction=(
                "You are a document intelligence assistant. "
                "Explain and summarize company documents accurately."
            ),
        )
        return {
            "answer": answer,
            "sources": self.retriever.get_sources(results),
        }

    def summarize_all(self, db: Session) -> str:
        docs = self.list_documents(db)
        if not docs:
            return "No documents have been uploaded yet."

        summaries: list[str] = []
        for doc in docs:
            if doc.status != "indexed":
                continue
            result = self.query(db, f"Summarize the document titled '{doc.title}'")
            summaries.append(f"## {doc.title}\n{result['answer']}")

        if not summaries:
            return "No indexed documents available for summarization."

        combined = "\n\n".join(summaries)
        return self.llm.generate(
            f"Create a comprehensive summary of all company documents:\n\n{combined}",
            system_instruction="You are creating an executive summary of company documents.",
        )
