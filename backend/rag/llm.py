"""Gemini LLM wrapper."""

from functools import lru_cache

from google.genai import types

from backend.config import get_settings
from backend.rag.gemini_client import get_gemini_client


class LLMService:
    def __init__(self) -> None:
        settings = get_settings()
        self.client = get_gemini_client()
        self.model_name = settings.gemini_model

    def generate(
        self,
        prompt: str,
        system_instruction: str | None = None,
        temperature: float = 0.3,
    ) -> str:
        config = types.GenerateContentConfig(
            temperature=temperature,
            system_instruction=system_instruction,
        )
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config=config,
        )
        return response.text or ""

    def generate_with_context(
        self,
        query: str,
        context: str,
        system_instruction: str | None = None,
    ) -> str:
        prompt = f"""Use the following context to answer the question.
If the context doesn't contain enough information, say so clearly.

CONTEXT:
{context}

QUESTION:
{query}

Provide a detailed, well-structured answer. Cite sources when possible."""
        return self.generate(prompt, system_instruction=system_instruction)


@lru_cache
def get_llm_service() -> LLMService:
    return LLMService()
