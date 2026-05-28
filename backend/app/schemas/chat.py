from uuid import UUID

from pydantic import BaseModel, Field


class AskQuestionRequest(BaseModel):
    question: str = Field(min_length=1)
    pdf_id: UUID
    match_count: int = Field(default=3, ge=1, le=20)
    gemini_model: str | None = None


class MatchResponse(BaseModel):
    answer: str
    page_number: int
    pdf_id: UUID
    similarity: float
    chunk_index: int | None = None
    page_start: int | None = None
    page_end: int | None = None
    section_path: str | None = None
    block_types: list[str] | None = None
    keyword_score: float | None = None
    rerank_score: float | None = None


class SourceResponse(BaseModel):
    source_id: str
    pdf_id: UUID
    chunk_index: int
    page_start: int
    page_end: int
    section_path: str | None = None
    block_types: list[str] | None = None
    text: str
    vector_score: float
    keyword_score: float
    combined_score: float
    rerank_score: float | None = None


class AskQuestionResponse(BaseModel):
    rag_answer: str
    matches: list[MatchResponse]
    sources: list[SourceResponse] = Field(default_factory=list)
    retrieval_strategy: str = "hybrid_chunk"
