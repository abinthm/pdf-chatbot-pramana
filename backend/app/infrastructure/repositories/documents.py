from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import delete, func, select, text
from sqlalchemy.orm import Session

from app.db.models import PdfBlock, PdfChunk, PdfDocument, PdfPage
from app.domain import DocumentStatus
from app.domain.chunking import PageText, TextChunk
from app.domain.entities import ChunkSearchMatch, SearchMatch
from app.domain.extraction import DocumentBlock


class DocumentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_document(
        self,
        organization_id: UUID,
        filename: str,
        size_bytes: int | None,
        content_sha256: str | None = None,
        idempotency_key: str | None = None,
        storage_path: str | None = None,
        webhook_url: str | None = None,
    ) -> PdfDocument:
        document = PdfDocument(
            organization_id=organization_id,
            filename=filename,
            size_bytes=size_bytes,
            content_sha256=content_sha256,
            idempotency_key=idempotency_key,
            storage_path=storage_path,
            webhook_url=webhook_url,
        )
        self.db.add(document)
        self.db.flush()
        return document

    def update_document_storage(self, document_id: UUID, storage_path: str) -> None:
        document = self.db.get(PdfDocument, document_id)
        if document:
            document.storage_path = storage_path

    def set_status(self, document_id: UUID, status: str) -> None:
        document = self.db.get(PdfDocument, document_id)
        if document:
            document.status = status

    def attach_job(self, document_id: UUID, job_id: str) -> None:
        document = self.db.get(PdfDocument, document_id)
        if document:
            document.job_id = job_id
            document.status = DocumentStatus.QUEUED
            document.error_message = None

    def start_processing(self, document_id: UUID) -> None:
        document = self.db.get(PdfDocument, document_id)
        if document:
            document.status = DocumentStatus.PROCESSING
            document.error_message = None
            document.processed_pages = 0
            document.processing_attempts += 1
            document.processing_started_at = datetime.now(timezone.utc)
            document.processing_completed_at = None

    def set_total_pages(self, document_id: UUID, total_pages: int) -> None:
        document = self.db.get(PdfDocument, document_id)
        if document:
            document.total_pages = total_pages

    def set_processed_pages(self, document_id: UUID, processed_pages: int) -> None:
        document = self.db.get(PdfDocument, document_id)
        if document:
            document.processed_pages = processed_pages

    def mark_failed(self, document_id: UUID, error_message: str) -> None:
        document = self.db.get(PdfDocument, document_id)
        if document:
            document.status = DocumentStatus.FAILED
            document.error_message = error_message[:4000]
            document.processing_completed_at = datetime.now(timezone.utc)

    def mark_ready(self, document_id: UUID) -> None:
        document = self.db.get(PdfDocument, document_id)
        if document:
            document.status = DocumentStatus.READY
            document.error_message = None
            document.processing_completed_at = datetime.now(timezone.utc)

    def mark_retry_exhausted(self, document_id: UUID, error_message: str) -> None:
        document = self.db.get(PdfDocument, document_id)
        if document:
            document.status = DocumentStatus.RETRY_EXHAUSTED
            document.error_message = error_message[:4000]
            document.processing_completed_at = datetime.now(timezone.utc)

    def can_retry(self, document: PdfDocument) -> bool:
        return document.processing_attempts < document.max_processing_attempts

    def get_document(self, document_id: UUID) -> PdfDocument | None:
        return self.db.get(PdfDocument, document_id)

    def get_document_for_org(self, organization_id: UUID, document_id: UUID) -> PdfDocument | None:
        return self.db.scalar(
            select(PdfDocument).where(PdfDocument.organization_id == organization_id, PdfDocument.id == document_id)
        )

    def get_document_by_idempotency_key(self, organization_id: UUID, idempotency_key: str) -> PdfDocument | None:
        return self.db.scalar(
            select(PdfDocument).where(
                PdfDocument.organization_id == organization_id,
                PdfDocument.idempotency_key == idempotency_key,
            )
        )

    def list_retryable_failed_documents(self, organization_id: UUID) -> list[PdfDocument]:
        return list(
            self.db.scalars(
                select(PdfDocument)
                .where(
                    PdfDocument.organization_id == organization_id,
                    PdfDocument.status.in_(("failed", "retry_exhausted")),
                )
                .order_by(PdfDocument.updated_at.desc())
            ).all()
        )

    def delete_pages(self, document_id: UUID) -> None:
        self.db.execute(delete(PdfPage).where(PdfPage.document_id == document_id))

    def delete_chunks(self, document_id: UUID) -> None:
        self.db.execute(delete(PdfChunk).where(PdfChunk.document_id == document_id))

    def delete_blocks(self, document_id: UUID) -> None:
        self.db.execute(delete(PdfBlock).where(PdfBlock.document_id == document_id))

    def count_chunks(self, document_id: UUID) -> int:
        return self.db.scalar(select(func.count()).select_from(PdfChunk).where(PdfChunk.document_id == document_id)) or 0

    def add_page(
        self,
        document_id: UUID,
        page_number: int,
        text_value: str,
        embedding: list[float],
        image_storage_path: str | None,
        text_storage_path: str | None,
    ) -> PdfPage:
        page = PdfPage(
            document_id=document_id,
            page_number=page_number,
            text=text_value,
            embedding=embedding,
            image_storage_path=image_storage_path,
            text_storage_path=text_storage_path,
        )
        self.db.add(page)
        self.db.flush()
        return page

    def add_chunk(self, document_id: UUID, chunk: TextChunk, embedding: list[float]) -> PdfChunk:
        pdf_chunk = PdfChunk(
            document_id=document_id,
            chunk_index=chunk.chunk_index,
            page_start=chunk.page_start,
            page_end=chunk.page_end,
            text=chunk.text,
            token_count=chunk.token_count,
            section_path=chunk.section_path,
            block_types=list(chunk.block_types),
            embedding=embedding,
        )
        self.db.add(pdf_chunk)
        self.db.flush()
        return pdf_chunk

    def get_chunks_by_indices(self, document_id: UUID, chunk_indices: list[int]) -> list[PdfChunk]:
        return list(
            self.db.scalars(
                select(PdfChunk)
                .where(PdfChunk.document_id == document_id, PdfChunk.chunk_index.in_(chunk_indices))
                .order_by(PdfChunk.chunk_index)
            ).all()
        )

    def list_page_texts(self, document_id: UUID) -> list[PageText]:
        rows = self.db.scalars(
            select(PdfPage).where(PdfPage.document_id == document_id).order_by(PdfPage.page_number)
        ).all()
        return [PageText(page_number=row.page_number, text=row.text) for row in rows]

    def add_blocks(self, document_id: UUID, blocks: list[DocumentBlock]) -> None:
        for block in blocks:
            self.db.add(
                PdfBlock(
                    document_id=document_id,
                    page_number=block.page_number,
                    sort_order=block.sort_order,
                    block_type=block.block_type,
                    section_path=block.section_path,
                    text=block.text,
                    bbox=block.bbox,
                    extra_metadata=block.metadata,
                )
            )
        self.db.flush()

    def list_blocks(self, document_id: UUID) -> list[DocumentBlock]:
        rows = self.db.scalars(
            select(PdfBlock).where(PdfBlock.document_id == document_id).order_by(PdfBlock.sort_order)
        ).all()
        return [
            DocumentBlock(
                page_number=row.page_number,
                sort_order=row.sort_order,
                block_type=row.block_type,
                section_path=row.section_path,
                text=row.text,
                bbox=row.bbox,
                metadata=row.extra_metadata,
            )
            for row in rows
        ]

    def list_documents(self, organization_id: UUID) -> list[PdfDocument]:
        return list(
            self.db.scalars(
                select(PdfDocument)
                .where(PdfDocument.organization_id == organization_id)
                .order_by(PdfDocument.created_at.desc())
            ).all()
        )

    def search_pages(
        self,
        organization_id: UUID,
        document_id: UUID,
        query_embedding: list[float],
        limit: int,
    ) -> list[SearchMatch]:
        rows = self.db.execute(
            text(
                """
                select
                    p.id,
                    p.document_id as pdf_id,
                    p.page_number,
                    p.text,
                    1 - (p.embedding <#> cast(:query_embedding as vector)) as similarity
                from pdf_pages p
                join pdf_documents d on d.id = p.document_id
                where p.document_id = :document_id
                  and d.organization_id = :organization_id
                order by p.embedding <#> cast(:query_embedding as vector)
                limit :limit
                """
            ),
            {
                "query_embedding": str(query_embedding),
                "organization_id": organization_id,
                "document_id": document_id,
                "limit": limit,
            },
        )
        return [SearchMatch(**row._mapping) for row in rows]

    def hybrid_search_chunks(
        self,
        organization_id: UUID,
        document_id: UUID,
        query: str,
        query_embedding: list[float],
        limit: int,
    ) -> list[ChunkSearchMatch]:
        rows = self.db.execute(
            text(
                """
                with query_values as (
                    select
                        cast(:query_embedding as vector) as embedding,
                        websearch_to_tsquery('english', :query) as tsquery
                ),
                scored as (
                    select
                        c.id,
                        c.document_id as pdf_id,
                        c.chunk_index,
                        c.page_start,
                    c.page_end,
                    c.text,
                    c.section_path,
                    c.block_types,
                    greatest(0, 1 - (c.embedding <#> q.embedding)) as vector_score,
                        ts_rank_cd(c.search_vector, q.tsquery) as keyword_score
                    from pdf_chunks c
                    join pdf_documents d on d.id = c.document_id
                    cross join query_values q
                    where c.document_id = :document_id
                      and d.organization_id = :organization_id
                )
                select
                    id,
                    pdf_id,
                    chunk_index,
                    page_start,
                    page_end,
                    text,
                    section_path,
                    block_types,
                    vector_score,
                    keyword_score,
                    ((0.72 * vector_score) + (0.28 * keyword_score)) as combined_score
                from scored
                order by combined_score desc
                limit :limit
                """
            ),
            {
                "query": query,
                "query_embedding": str(query_embedding),
                "organization_id": organization_id,
                "document_id": document_id,
                "limit": limit,
            },
        )
        return [ChunkSearchMatch(**row._mapping) for row in rows]
