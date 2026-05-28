from enum import Enum


class DocumentStatus(str, Enum):
    UPLOADED = "uploaded"
    QUEUED = "queued"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"
    RETRY_EXHAUSTED = "retry_exhausted"


class BlockType(str, Enum):
    HEADING = "heading"
    TABLE = "table"
    LIST_ITEM = "list_item"
    PARAGRAPH = "paragraph"


class ExtractionProvider(str, Enum):
    BASELINE = "baseline"
    LLAMAPARSE = "llamaparse"


class RetrievalStrategy(str, Enum):
    HYBRID_CHUNK_RERANK = "hybrid_chunk_rerank"
    LEGACY_PAGE_FALLBACK = "legacy_page_fallback"
