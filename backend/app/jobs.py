from uuid import UUID

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.infrastructure.repositories.documents import DocumentRepository
from app.services.document_processor import DocumentProcessor


def process_pdf_document(document_id: str, force: bool = False) -> None:
    settings = get_settings()
    with SessionLocal() as db:
        repository = DocumentRepository(db)
        processor = DocumentProcessor(settings, repository)
        processor.process(UUID(document_id), force=force)
