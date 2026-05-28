import hashlib
import re
import tempfile
from pathlib import Path
from uuid import UUID

from fastapi import UploadFile
from rq import Retry

from app.core.config import Settings
from app.domain.auth import RequestContext
from app.jobs import process_pdf_document
from app.infrastructure.queue import get_pdf_queue
from app.infrastructure.repositories.documents import DocumentRepository
from app.infrastructure.storage import get_storage_client


def sanitize_filename(original_name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", original_name)


class DocumentService:
    def __init__(self, settings: Settings, repository: DocumentRepository, context: RequestContext) -> None:
        self.settings = settings
        self.repository = repository
        self.context = context
        self._storage = None

    @property
    def storage(self):
        if self._storage is None:
            self._storage = get_storage_client(self.settings)
        return self._storage

    def _document_response(self, document, message: str, progress_percent: int | None = None) -> dict:
        response = {
            "id": document.id,
            "name": document.filename,
            "upload_date": document.created_at,
            "storage_path": document.storage_path,
            "size": document.size_bytes,
            "content_sha256": document.content_sha256,
            "idempotency_key": document.idempotency_key,
            "status": document.status,
            "job_id": document.job_id,
            "organization_id": document.organization_id,
            "processing_attempts": document.processing_attempts,
            "max_processing_attempts": document.max_processing_attempts,
            "total_pages": document.total_pages,
            "processed_pages": document.processed_pages,
            "error_message": document.error_message,
            "webhook_url": document.webhook_url,
            "message": message,
            "uploaded_images": [],
            "uploaded_texts": [],
        }
        if progress_percent is not None:
            response["progress_percent"] = progress_percent
        return response

    def _enqueue_processing(self, document_id: UUID, force: bool = False) -> str:
        job = get_pdf_queue().enqueue(
            process_pdf_document,
            str(document_id),
            force,
            job_timeout="30m",
            result_ttl=86400,
            failure_ttl=604800,
            retry=Retry(max=2, interval=[60, 300]),
        )
        return job.id

    async def ingest_pdf(
        self,
        file: UploadFile,
        idempotency_key: str | None = None,
        webhook_url: str | None = None,
    ) -> dict:
        if not file.filename or not file.filename.lower().endswith(".pdf"):
            raise ValueError("Only PDF files are allowed.")

        if idempotency_key:
            existing = self.repository.get_document_by_idempotency_key(self.context.organization_id, idempotency_key)
            if existing:
                return self._document_response(existing, "Existing PDF upload returned for idempotency key.")

        with tempfile.TemporaryDirectory() as temp_dir_name:
            temp_dir = Path(temp_dir_name)
            local_pdf = temp_dir / sanitize_filename(file.filename)
            content = await file.read()
            local_pdf.write_bytes(content)
            content_sha256 = hashlib.sha256(content).hexdigest()

            max_bytes = self.settings.upload_max_mb * 1024 * 1024
            if local_pdf.stat().st_size > max_bytes:
                raise OverflowError(f"File exceeds {self.settings.upload_max_mb}MB upload limit.")

            document = self.repository.create_document(
                self.context.organization_id,
                file.filename,
                local_pdf.stat().st_size,
                content_sha256=content_sha256,
                idempotency_key=idempotency_key,
                webhook_url=webhook_url,
            )
            safe_name = sanitize_filename(file.filename)
            pdf_storage_path = f"{document.id}/{safe_name}"
            self.storage.upload_file(self.settings.bucket_pdfs, pdf_storage_path, local_pdf, "application/pdf")
            self.repository.update_document_storage(document.id, pdf_storage_path)
            self.repository.db.commit()
            self.repository.db.refresh(document)

            try:
                job_id = self._enqueue_processing(document.id)
            except Exception as exc:
                self.repository.mark_failed(document.id, f"Failed to enqueue processing job: {exc}")
                self.repository.db.commit()
                raise RuntimeError("PDF was uploaded, but processing could not be queued.") from exc

            self.repository.attach_job(document.id, job_id)
            self.repository.db.commit()
            self.repository.db.refresh(document)

            return self._document_response(document, "PDF uploaded and queued for OCR and embedding.")

    def list_pdfs(self) -> list[dict]:
        return [
            {
                "id": document.id,
                "name": document.filename,
                "upload_date": document.created_at,
                "storage_path": document.storage_path,
                "size": document.size_bytes,
                "content_sha256": document.content_sha256,
                "idempotency_key": document.idempotency_key,
                "status": document.status,
                "job_id": document.job_id,
                "organization_id": document.organization_id,
                "processing_attempts": document.processing_attempts,
                "max_processing_attempts": document.max_processing_attempts,
                "total_pages": document.total_pages,
                "processed_pages": document.processed_pages,
                "error_message": document.error_message,
                "webhook_url": document.webhook_url,
            }
            for document in self.repository.list_documents(self.context.organization_id)
        ]

    def get_status(self, document_id: UUID) -> dict:
        document = self.repository.get_document_for_org(self.context.organization_id, document_id)
        if document is None:
            raise ValueError(f"Document not found: {document_id}")
        total_pages = document.total_pages or 0
        progress_percent = 0
        if document.status == "ready":
            progress_percent = 100
        elif total_pages > 0:
            progress_percent = min(99, int((document.processed_pages / total_pages) * 100))

        return {
            "id": document.id,
            "name": document.filename,
            "upload_date": document.created_at,
            "storage_path": document.storage_path,
            "size": document.size_bytes,
            "content_sha256": document.content_sha256,
            "idempotency_key": document.idempotency_key,
            "status": document.status,
            "job_id": document.job_id,
            "organization_id": document.organization_id,
            "processing_attempts": document.processing_attempts,
            "max_processing_attempts": document.max_processing_attempts,
            "total_pages": document.total_pages,
            "processed_pages": document.processed_pages,
            "error_message": document.error_message,
            "webhook_url": document.webhook_url,
            "progress_percent": progress_percent,
        }

    def retry_processing(self, document_id: UUID) -> dict:
        document = self.repository.get_document_for_org(self.context.organization_id, document_id)
        if document is None:
            raise ValueError(f"Document not found: {document_id}")
        if document.status not in {"failed", "retry_exhausted"}:
            raise RuntimeError(f"Document is not retryable from status: {document.status}")
        if not self.repository.can_retry(document):
            raise RuntimeError("Document has exhausted processing attempts.")

        job_id = self._enqueue_processing(document.id)
        self.repository.attach_job(document.id, job_id)
        self.repository.db.commit()
        self.repository.db.refresh(document)
        return self._document_response(document, "PDF processing requeued.")

    def reindex_document(self, document_id: UUID) -> dict:
        document = self.repository.get_document_for_org(self.context.organization_id, document_id)
        if document is None:
            raise ValueError(f"Document not found: {document_id}")
        if document.status not in {"ready", "failed", "retry_exhausted"}:
            raise RuntimeError(f"Document cannot be reindexed from status: {document.status}")

        job_id = self._enqueue_processing(document.id, force=True)
        self.repository.attach_job(document.id, job_id)
        self.repository.db.commit()
        self.repository.db.refresh(document)
        return self._document_response(document, "PDF reindex queued.")
