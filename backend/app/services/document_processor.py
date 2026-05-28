import logging
import tempfile
from pathlib import Path
from uuid import UUID

import httpx

from app.core.config import Settings
from app.infrastructure.ai.embeddings import SentenceTransformerEmbeddingProvider
from app.infrastructure.extraction.baseline import BaselineStructuredExtractor
from app.infrastructure.extraction.llamaparse import LlamaParseExtractor
from app.infrastructure.ocr.google_vision import GoogleVisionOcr
from app.infrastructure.pdf.renderer import PdfRenderer
from app.infrastructure.repositories.documents import DocumentRepository
from app.infrastructure.storage import get_storage_client
from app.services.chunking import SemanticTextChunker


logger = logging.getLogger(__name__)


class DocumentProcessor:
    def __init__(self, settings: Settings, repository: DocumentRepository) -> None:
        self.settings = settings
        self.repository = repository
        self.storage = get_storage_client(settings)
        self.renderer = PdfRenderer(settings.pdf_render_dpi)
        if settings.vision_credentials_path:
            self.ocr = GoogleVisionOcr(settings.vision_credentials_path)
        else:
            logger.warning("VISION_CREDENTIALS_PATH is not configured. Google Vision OCR baseline fallback is disabled.")
            self.ocr = None
        self.embeddings = SentenceTransformerEmbeddingProvider(settings.embedding_model_name)
        self.extractor = BaselineStructuredExtractor()
        self.chunker = SemanticTextChunker()

    def process(self, document_id: UUID, force: bool = False) -> None:
        document = self.repository.get_document(document_id)
        if document is None:
            raise ValueError(f"Document not found: {document_id}")
        if not document.storage_path:
            raise ValueError(f"Document has no storage path: {document_id}")
        if document.status == "ready" and self.repository.count_chunks(document_id) > 0 and not force:
            return
        if not force and not self.repository.can_retry(document):
            self.repository.mark_retry_exhausted(document_id, "Maximum processing attempts exhausted.")
            self.repository.db.commit()
            return

        self.repository.start_processing(document_id)
        self.repository.delete_pages(document_id)
        self.repository.delete_blocks(document_id)
        self.repository.delete_chunks(document_id)
        self.repository.db.commit()

        try:
            with tempfile.TemporaryDirectory() as temp_dir_name:
                temp_dir = Path(temp_dir_name)
                local_pdf = temp_dir / document.filename
                self.storage.download_file(self.settings.bucket_pdfs, document.storage_path, local_pdf)

                processed_via_llamaparse = False
                if self.settings.extraction_provider == "llamaparse" and self.settings.llamaparse_api_key:
                    try:
                        logger.info("LlamaParse layout extraction enabled. Ingesting...")
                        parser = LlamaParseExtractor(self.settings.llamaparse_api_key)
                        blocks = parser.parse_pdf_to_blocks(local_pdf)
                        if not blocks:
                            raise RuntimeError("LlamaParse did not produce any structured blocks.")

                        # Group block texts by page to populate pdf_pages for compatibility
                        page_groups = {}
                        for block in blocks:
                            page_groups.setdefault(block.page_number, []).append(block.text)

                        self.repository.set_total_pages(document_id, len(page_groups))
                        self.repository.db.commit()

                        for index, (page_num, text_parts) in enumerate(sorted(page_groups.items()), start=1):
                            page_text = "\n\n".join(text_parts)
                            page_embedding = self.embeddings.embed(page_text)
                            self.repository.add_page(
                                document_id,
                                page_num,
                                page_text,
                                page_embedding,
                                image_storage_path=None,
                                text_storage_path=None,
                            )
                            self.repository.set_processed_pages(document_id, index)
                            self.repository.db.commit()

                        self.repository.add_blocks(document_id, blocks)
                        self.repository.db.commit()

                        processed_via_llamaparse = True
                        logger.info("LlamaParse extraction finished successfully.")
                    except Exception as exc:
                        logger.warning(
                            f"LlamaParse parsing failed ({exc}). Falling back seamlessly to Google Vision baseline."
                        )
                        self.repository.delete_pages(document_id)
                        self.repository.delete_blocks(document_id)
                        self.repository.db.commit()

                if not processed_via_llamaparse:
                    logger.info("Running Google Vision OCR baseline pipeline...")
                    image_dir = temp_dir / "images"
                    image_paths = self.renderer.render_to_images(local_pdf, image_dir)
                    if not image_paths:
                        raise RuntimeError("PDF renderer did not produce any page images.")
                    self.repository.set_total_pages(document_id, len(image_paths))
                    self.repository.db.commit()

                    for index, image_path in enumerate(image_paths, start=1):
                        page_number = int(image_path.stem.split("_")[1])
                        image_storage_path = f"{document_id}/{image_path.name}"
                        self.storage.upload_file(
                            self.settings.bucket_images,
                            image_storage_path,
                            image_path,
                            "image/jpeg",
                            upsert=True,
                        )

                        # Extract text using PyMuPDF (fitz) first, falling back to OCR if digitally empty
                        text_value = ""
                        try:
                            import fitz
                            with fitz.open(local_pdf) as doc:
                                if page_number <= len(doc):
                                    page = doc[page_number - 1]
                                    text_value = page.get_text().strip()
                        except Exception as e_exc:
                            logger.warning(f"Digital text extraction failed on page {page_number}: {e_exc}")

                        if not text_value:
                            if self.ocr:
                                logger.info(f"Page {page_number} is digitally empty/scanned. Running Google Vision OCR...")
                                text_value = self.ocr.extract_text(image_path)
                            else:
                                try:
                                    import pytesseract
                                    from PIL import Image
                                    logger.info(f"Page {page_number} is digitally empty/scanned. Running local Tesseract OCR...")
                                    text_value = pytesseract.image_to_string(Image.open(image_path)).strip()
                                except Exception as t_exc:
                                    logger.warning(f"Local Tesseract OCR fallback failed/not installed: {t_exc}")
                                    text_value = ""

                        # Final fallback to ensure vector embedding runs smoothly
                        if not text_value:
                            text_value = f"[Page {page_number} contains no extractable text]"

                        text_path = image_path.with_name(f"{image_path.stem}_text.txt")
                        text_path.write_text(text_value, encoding="utf-8")
                        text_storage_path = f"{document_id}/{text_path.name}"
                        self.storage.upload_file(
                            self.settings.bucket_text,
                            text_storage_path,
                            text_path,
                            "text/plain",
                            upsert=True,
                        )

                        embedding = self.embeddings.embed(text_value)
                        self.repository.add_page(
                            document_id,
                            page_number,
                            text_value,
                            embedding,
                            image_storage_path,
                            text_storage_path,
                        )
                        self.repository.set_processed_pages(document_id, index)
                        self.repository.db.commit()

                    page_texts = self.repository.list_page_texts(document_id)
                    blocks = self.extractor.build_blocks(page_texts)
                    if not blocks:
                        raise RuntimeError("No structured document blocks were produced from OCR text.")
                    self.repository.add_blocks(document_id, blocks)
                    self.repository.db.commit()

                chunks = self.chunker.chunk_blocks(blocks)
                if not chunks:
                    raise RuntimeError("No searchable chunks were produced from OCR text.")
                for chunk in chunks:
                    chunk_embedding = self.embeddings.embed(chunk.text)
                    self.repository.add_chunk(document_id, chunk, chunk_embedding)
                self.repository.db.commit()

                self.repository.mark_ready(document_id)
                self.repository.db.commit()
                
                # Trigger completion webhook
                self._trigger_webhook(document_id)
        except Exception as exc:
            self.repository.db.rollback()
            current = self.repository.get_document(document_id)
            if current and not self.repository.can_retry(current):
                self.repository.mark_retry_exhausted(document_id, str(exc))
            else:
                self.repository.mark_failed(document_id, str(exc))
            self.repository.db.commit()
            
            # Trigger failure webhook
            self._trigger_webhook(document_id)
            raise

    def _trigger_webhook(self, document_id: UUID) -> None:
        document = self.repository.get_document(document_id)
        if not document or not document.webhook_url:
            return

        payload = {
            "document_id": str(document.id),
            "organization_id": str(document.organization_id),
            "filename": document.filename,
            "status": document.status,
            "job_id": document.job_id,
            "processing_attempts": document.processing_attempts,
            "max_processing_attempts": document.max_processing_attempts,
            "total_pages": document.total_pages,
            "processed_pages": document.processed_pages,
            "error_message": document.error_message,
            "storage_path": document.storage_path,
            "size_bytes": document.size_bytes,
        }

        logger.info(f"Triggering webhook for document {document_id} to {document.webhook_url} with status {document.status}")
        try:
            with httpx.Client(timeout=10.0) as client:
                response = client.post(
                    document.webhook_url,
                    json=payload,
                    headers={"Content-Type": "application/json", "User-Agent": "pdf-chatbot-webhook-dispatcher/1.0"}
                )
                response.raise_for_status()
                logger.info(f"Webhook triggered successfully for document {document_id}. Status: {response.status_code}")
        except Exception as exc:
            logger.error(f"Failed to dispatch webhook for document {document_id} to {document.webhook_url}: {exc}")
