from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class SearchMatch:
    id: UUID
    pdf_id: UUID
    page_number: int
    text: str
    similarity: float


@dataclass(frozen=True)
class ChunkSearchMatch:
    id: UUID
    pdf_id: UUID
    chunk_index: int
    page_start: int
    page_end: int
    text: str
    section_path: str | None
    block_types: list[str] | None
    vector_score: float
    keyword_score: float
    combined_score: float
    rerank_score: float | None = None
