from dataclasses import dataclass


@dataclass(frozen=True)
class PageText:
    page_number: int
    text: str


@dataclass(frozen=True)
class TextChunk:
    chunk_index: int
    page_start: int
    page_end: int
    text: str
    token_count: int
    section_path: str | None = None
    block_types: tuple[str, ...] = ()
