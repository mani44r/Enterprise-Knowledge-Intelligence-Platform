"""Qdrant vector store client for local embedding storage."""

from functools import lru_cache
from typing import Any
from uuid import uuid4

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    VectorParams,
)

from backend.config import get_settings

COLLECTIONS = {
    "documents": "company_documents",
    "repositories": "company_repositories",
    "meetings": "company_meetings",
    "memory": "company_memory",
}

class VectorStore:
    def __init__(self) -> None:
        settings = get_settings()
        self.vector_size = settings.embedding_dimension
        self.client = QdrantClient(path=settings.qdrant_path)
        self._ensure_collections()

    def _ensure_collections(self) -> None:
        existing = {c.name for c in self.client.get_collections().collections}
        for collection_name in COLLECTIONS.values():
            if collection_name in existing:
                info = self.client.get_collection(collection_name)
                current_size = info.config.params.vectors.size
                if current_size != self.vector_size:
                    self.client.delete_collection(collection_name)
                    existing.discard(collection_name)

            if collection_name not in existing:
                self.client.create_collection(
                    collection_name=collection_name,
                    vectors_config=VectorParams(
                        size=self.vector_size, distance=Distance.COSINE
                    ),
                )

    def _collection(self, source_type: str) -> str:
        if source_type not in COLLECTIONS:
            raise ValueError(f"Unknown source type: {source_type}")
        return COLLECTIONS[source_type]

    def upsert_chunks(
        self,
        source_type: str,
        chunks: list[dict[str, Any]],
        embeddings: list[list[float]],
    ) -> int:
        collection = self._collection(source_type)
        points = []
        for chunk, embedding in zip(chunks, embeddings):
            point_id = str(uuid4())
            payload = {
                "text": chunk["text"],
                "source_id": chunk.get("source_id"),
                "source_type": source_type,
                "metadata": chunk.get("metadata", {}),
            }
            points.append(
                PointStruct(id=point_id, vector=embedding, payload=payload)
            )

        batch_size = 100
        for i in range(0, len(points), batch_size):
            self.client.upsert(
                collection_name=collection,
                points=points[i : i + batch_size],
            )
        return len(points)

    def search(
        self,
        source_type: str,
        query_embedding: list[float],
        top_k: int | None = None,
        source_id: int | None = None,
    ) -> list[dict[str, Any]]:
        settings = get_settings()
        collection = self._collection(source_type)
        k = top_k or settings.top_k

        query_filter = None
        if source_id is not None:
            query_filter = Filter(
                must=[
                    FieldCondition(
                        key="source_id",
                        match=MatchValue(value=source_id),
                    )
                ]
            )

        results = self.client.search(
            collection_name=collection,
            query_vector=query_embedding,
            limit=k,
            query_filter=query_filter,
        )

        return [
            {
                "text": hit.payload["text"],
                "score": hit.score,
                "source_id": hit.payload.get("source_id"),
                "source_type": hit.payload.get("source_type"),
                "metadata": hit.payload.get("metadata", {}),
            }
            for hit in results
        ]

    def search_all(
        self,
        query_embedding: list[float],
        top_k: int | None = None,
    ) -> list[dict[str, Any]]:
        settings = get_settings()
        k = top_k or settings.top_k
        all_results: list[dict[str, Any]] = []

        for source_type in COLLECTIONS:
            results = self.search(source_type, query_embedding, top_k=k)
            all_results.extend(results)

        all_results.sort(key=lambda x: x["score"], reverse=True)
        return all_results[:k]

    def delete_by_source(self, source_type: str, source_id: int) -> None:
        collection = self._collection(source_type)
        self.client.delete(
            collection_name=collection,
            points_selector=Filter(
                must=[
                    FieldCondition(
                        key="source_id",
                        match=MatchValue(value=source_id),
                    )
                ]
            ),
        )

    def count_points(self, source_type: str) -> int:
        collection = self._collection(source_type)
        info = self.client.get_collection(collection)
        return info.points_count


@lru_cache
def get_vector_store() -> VectorStore:
    return VectorStore()
