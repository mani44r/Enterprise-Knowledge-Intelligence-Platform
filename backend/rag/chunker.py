"""Text chunking utilities."""

import re
from typing import Any


def chunk_text(
    text: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
    metadata: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    if not text or not text.strip():
        return []

    text = re.sub(r"\s+", " ", text.strip())
    chunks: list[dict[str, Any]] = []
    start = 0
    idx = 0

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]

        if end < len(text):
            last_period = chunk.rfind(". ")
            last_newline = chunk.rfind("\n")
            break_point = max(last_period, last_newline)
            if break_point > chunk_size // 2:
                chunk = chunk[: break_point + 1]
                end = start + break_point + 1

        chunks.append(
            {
                "text": chunk.strip(),
                "chunk_index": idx,
                "metadata": metadata or {},
            }
        )
        idx += 1
        start = end - chunk_overlap if end < len(text) else end

    return chunks


def chunk_by_sections(
    text: str,
    section_pattern: str = r"\n#{1,3}\s+",
    max_chunk_size: int = 1500,
) -> list[dict[str, Any]]:
    sections = re.split(section_pattern, text)
    chunks: list[dict[str, Any]] = []

    for i, section in enumerate(sections):
        section = section.strip()
        if not section:
            continue
        if len(section) <= max_chunk_size:
            chunks.append({"text": section, "chunk_index": i, "metadata": {"section": i}})
        else:
            sub_chunks = chunk_text(section, chunk_size=max_chunk_size)
            for sc in sub_chunks:
                sc["metadata"]["section"] = i
                chunks.append(sc)

    return chunks
