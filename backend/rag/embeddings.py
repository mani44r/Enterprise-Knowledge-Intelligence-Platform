"""Gemini embedding service."""

from functools import lru_cache

from google.genai import types

from backend.config import get_settings
from backend.rag.gemini_client import get_gemini_client


class EmbeddingService:
    def __init__(self) -> None:
        settings = get_settings()
        self.client = get_gemini_client()
        self.model = settings.gemini_embedding_model

    def embed_text(self, text: str) -> list[float]:
        result = self.client.models.embed_content(
            model=self.model,
            contents=text,
            config=types.EmbedContentConfig(task_type="RETRIEVAL_DOCUMENT"),
        )
        return list(result.embeddings[0].values)

    def embed_query(self, query: str) -> list[float]:
        result = self.client.models.embed_content(
            model=self.model,
            contents=query,
            config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY"),
        )
        return list(result.embeddings[0].values)

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_text(text) for text in texts]


@lru_cache
def get_embedding_service() -> EmbeddingService:
    return EmbeddingService()
