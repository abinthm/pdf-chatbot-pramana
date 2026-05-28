from typing import Protocol

from app.domain.chunking import PageText
from app.domain.entities import ChunkSearchMatch
from app.domain.extraction import DocumentBlock


class EmbeddingProvider(Protocol):
    def embed(self, text: str) -> list[float]:
        ...


class AnswerGenerator(Protocol):
    def answer(self, question: str, context: str, model_name: str | None = None) -> str:
        ...


class Reranker(Protocol):
    def rerank(self, question: str, matches: list[ChunkSearchMatch], limit: int) -> list[ChunkSearchMatch]:
        ...


class DocumentStructureExtractor(Protocol):
    def build_blocks(self, pages: list[PageText]) -> list[DocumentBlock]:
        ...
