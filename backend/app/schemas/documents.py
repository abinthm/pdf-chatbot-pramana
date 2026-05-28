from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class PdfResponse(BaseModel):
    id: UUID
    organization_id: UUID | None = None
    name: str
    upload_date: datetime
    storage_path: str | None = None
    size: int | None = None
    content_sha256: str | None = None
    idempotency_key: str | None = None
    status: str | None = None
    job_id: str | None = None
    processing_attempts: int = 0
    max_processing_attempts: int = 3
    total_pages: int | None = None
    processed_pages: int = 0
    error_message: str | None = None
    webhook_url: str | None = None


class PdfStatusResponse(PdfResponse):
    progress_percent: int


class UploadPdfResponse(PdfResponse):
    message: str
    uploaded_images: list[str] = Field(default_factory=list)
    uploaded_texts: list[str] = Field(default_factory=list)


class PdfListResponse(BaseModel):
    items: list[PdfResponse]
