from dataclasses import dataclass


@dataclass(frozen=True)
class DocumentBlock:
    page_number: int
    sort_order: int
    block_type: str
    text: str
    section_path: str | None = None
    bbox: dict | None = None
    metadata: dict | None = None
