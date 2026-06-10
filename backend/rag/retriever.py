"""RAG retrieval service."""

from typing import Any

from backend.config import get_settings
from backend.rag.embeddings import get_embedding_service
from backend.vectorstore.qdrant_client import get_vector_store


class Retriever:
    def __init__(self) -> None:
        self.embeddings = get_embedding_service()
        self.vector_store = get_vector_store()
        self.settings = get_settings()

    def retrieve(
        self,
        query: str,
        source_type: str | None = None,
        source_id: int | None = None,
        top_k: int | None = None,
    ) -> list[dict[str, Any]]:
        query_embedding = self.embeddings.embed_query(query)
        k = top_k or self.settings.top_k

        if source_type:
            return self.vector_store.search(
                source_type=source_type,
                query_embedding=query_embedding,
                top_k=k,
                source_id=source_id,
            )
        return self.vector_store.search_all(query_embedding, top_k=k)

    def format_context(self, results: list[dict[str, Any]]) -> str:
        if not results:
            return "No relevant context found."

        parts: list[str] = []
        for i, result in enumerate(results, 1):
            meta = result.get("metadata", {})
            source_info = meta.get("filename") or meta.get("title") or meta.get("file_path", "")
            parts.append(
                f"[Source {i}] ({result.get('source_type', 'unknown')}) "
                f"{source_info}\n{result['text']}"
            )
        return "\n\n---\n\n".join(parts)

    def get_sources(self, results: list[dict[str, Any]]) -> list[dict]:
        sources: list[dict] = []
        seen: set[str] = set()

        for result in results:
            meta = result.get("metadata", {})
            key = f"{result.get('source_type')}_{result.get('source_id')}_{meta.get('filename', '')}"
            if key in seen:
                continue
            seen.add(key)
            sources.append(
                {
                    "source_type": result.get("source_type"),
                    "source_id": result.get("source_id"),
                    "score": round(result.get("score", 0), 4),
                    "filename": meta.get("filename") or meta.get("title") or meta.get("file_path"),
                    "snippet": result["text"][:200] + "...",
                }
            )
        return sources
