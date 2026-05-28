from uuid import UUID

from app.core.config import Settings
from app.domain.auth import RequestContext
from app.domain.entities import ChunkSearchMatch
from app.infrastructure.ai.embeddings import SentenceTransformerEmbeddingProvider
from app.infrastructure.ai.llm import GeminiAnswerGenerator
from app.infrastructure.ai.reranker import LexicalReranker, TransformerReranker
from app.infrastructure.repositories.documents import DocumentRepository


class ChatService:
    def __init__(self, settings: Settings, repository: DocumentRepository, context: RequestContext) -> None:
        self.repository = repository
        self.context = context
        self.embeddings = SentenceTransformerEmbeddingProvider(settings.embedding_model_name)
        try:
            self.reranker = TransformerReranker(settings.reranker_model_name)
        except Exception as exc:
            import logging
            logging.getLogger(__name__).warning(
                f"Failed to initialize TransformerReranker ({exc}). Falling back to LexicalReranker."
            )
            self.reranker = LexicalReranker()
        self.answer_generator = GeminiAnswerGenerator(
            settings.gemini_api_key,
            settings.gemini_model,
            settings.gemini_fallback_model,
        )

    def ask(self, question: str, pdf_id: UUID, match_count: int, model_name: str | None) -> dict:
        document = self.repository.get_document_for_org(self.context.organization_id, pdf_id)
        if document is None:
            raise ValueError(f"Document not found: {pdf_id}")
        if document.status != "ready":
            raise RuntimeError(f"Document is not ready for chat. Current status: {document.status}")

        question_embedding = self.embeddings.embed(question)
        candidate_count = max(match_count * 6, 20)
        chunk_matches = self.repository.hybrid_search_chunks(
            self.context.organization_id,
            pdf_id,
            question,
            question_embedding,
            candidate_count,
        )
        reranked_matches = self.reranker.rerank(question, chunk_matches, match_count)

        if reranked_matches:
            context = self._build_expanded_context(pdf_id, reranked_matches)
            return {
                "rag_answer": self.answer_generator.answer(question, context, model_name),
                "matches": [
                    {
                        "answer": match.text,
                        "page_number": match.page_start,
                        "pdf_id": match.pdf_id,
                        "similarity": match.vector_score,
                        "chunk_index": match.chunk_index,
                        "page_start": match.page_start,
                        "page_end": match.page_end,
                        "section_path": match.section_path,
                        "block_types": match.block_types,
                        "keyword_score": match.keyword_score,
                        "rerank_score": match.rerank_score,
                    }
                    for match in reranked_matches
                ],
                "sources": [
                    {
                        "source_id": f"S{index}",
                        "pdf_id": match.pdf_id,
                        "chunk_index": match.chunk_index,
                        "page_start": match.page_start,
                        "page_end": match.page_end,
                        "section_path": match.section_path,
                        "block_types": match.block_types,
                        "text": match.text,
                        "vector_score": match.vector_score,
                        "keyword_score": match.keyword_score,
                        "combined_score": match.combined_score,
                        "rerank_score": match.rerank_score,
                    }
                    for index, match in enumerate(reranked_matches, start=1)
                ],
                "retrieval_strategy": "hybrid_chunk_rerank",
            }

        page_matches = self.repository.search_pages(self.context.organization_id, pdf_id, question_embedding, match_count)
        if not page_matches:
            return {
                "rag_answer": "I couldn't find any relevant information in the PDF to answer your question.",
                "matches": [],
                "sources": [],
                "retrieval_strategy": "hybrid_chunk_rerank",
            }

        context = "\n\n".join(f"[S{index}] Page {match.page_number}\n{match.text}" for index, match in enumerate(page_matches, start=1))
        return {
            "rag_answer": self.answer_generator.answer(question, context, model_name),
            "matches": [
                {
                    "answer": match.text,
                    "page_number": match.page_number,
                    "pdf_id": match.pdf_id,
                    "similarity": match.similarity,
                }
                for match in page_matches
            ],
            "sources": [],
            "retrieval_strategy": "legacy_page_fallback",
        }

    def _build_expanded_context(self, pdf_id: UUID, matches: list[ChunkSearchMatch]) -> str:
        if not matches:
            return ""

        # 1. Determine all chunk indices to fetch (sliding window expansion)
        target_indices = set()
        for match in matches:
            idx = match.chunk_index
            target_indices.add(idx)
            if idx > 0:
                target_indices.add(idx - 1)
            target_indices.add(idx + 1)

        # 2. Fetch all unique chunks from database in one query
        db_chunks = self.repository.get_chunks_by_indices(pdf_id, list(target_indices))
        chunk_by_idx = {chunk.chunk_index: chunk for chunk in db_chunks}

        # 3. Group continuous contiguous sequences of chunks
        sorted_indices = sorted(target_indices)
        blocks = []
        current_block = []

        for idx in sorted_indices:
            if idx in chunk_by_idx:
                if not current_block or idx == current_block[-1] + 1:
                    current_block.append(idx)
                else:
                    blocks.append(current_block)
                    current_block = [idx]
        if current_block:
            blocks.append(current_block)

        # 4. Construct seamless text narrative with citation labels
        sections = []
        for index, block_indices in enumerate(blocks, start=1):
            block_chunks = [chunk_by_idx[idx] for idx in block_indices]
            
            pages = sorted({c.page_start for c in block_chunks} | {c.page_end for c in block_chunks})
            page_label = f"pages {min(pages)}-{max(pages)}" if min(pages) != max(pages) else f"page {min(pages)}"
            
            merged_text = "\n\n".join(c.text for c in block_chunks).strip()
            
            first_chunk = block_chunks[0]
            section_label = f", section: {first_chunk.section_path}" if first_chunk.section_path else ""
            
            # Combine block types from the chunk block sequence
            block_types = sorted({b for c in block_chunks for b in (c.block_types or [])})
            block_label = f", blocks: {', '.join(block_types)}" if block_types else ""
            
            sections.append(
                f"[S{index}] {page_label}, chunks {min(block_indices)}-{max(block_indices)}{section_label}{block_label}\n{merged_text}"
            )
        return "\n\n".join(sections)

    def _build_cited_context(self, matches) -> str:
        sections = []
        for index, match in enumerate(matches, start=1):
            page_label = (
                f"pages {match.page_start}-{match.page_end}"
                if match.page_start != match.page_end
                else f"page {match.page_start}"
            )
            section_label = f", section: {match.section_path}" if match.section_path else ""
            block_label = f", blocks: {', '.join(match.block_types)}" if match.block_types else ""
            sections.append(f"[S{index}] {page_label}, chunk {match.chunk_index}{section_label}{block_label}\n{match.text}")
        return "\n\n".join(sections)

    def ask_stream(self, question: str, pdf_id: UUID, match_count: int, model_name: str | None):
        document = self.repository.get_document_for_org(self.context.organization_id, pdf_id)
        if document is None:
            raise ValueError(f"Document not found: {pdf_id}")
        if document.status != "ready":
            raise RuntimeError(f"Document is not ready for chat. Current status: {document.status}")

        question_embedding = self.embeddings.embed(question)
        candidate_count = max(match_count * 6, 20)
        chunk_matches = self.repository.hybrid_search_chunks(
            self.context.organization_id,
            pdf_id,
            question,
            question_embedding,
            candidate_count,
        )
        reranked_matches = self.reranker.rerank(question, chunk_matches, match_count)

        if reranked_matches:
            context = self._build_expanded_context(pdf_id, reranked_matches)
            yield {
                "type": "metadata",
                "matches": [
                    {
                        "answer": match.text,
                        "page_number": match.page_start,
                        "pdf_id": str(match.pdf_id),
                        "similarity": match.vector_score,
                        "chunk_index": match.chunk_index,
                        "page_start": match.page_start,
                        "page_end": match.page_end,
                        "section_path": match.section_path,
                        "block_types": match.block_types,
                        "keyword_score": match.keyword_score,
                        "rerank_score": match.rerank_score,
                    }
                    for match in reranked_matches
                ],
                "sources": [
                    {
                        "source_id": f"S{index}",
                        "pdf_id": str(match.pdf_id),
                        "chunk_index": match.chunk_index,
                        "page_start": match.page_start,
                        "page_end": match.page_end,
                        "section_path": match.section_path,
                        "block_types": match.block_types,
                        "text": match.text,
                        "vector_score": match.vector_score,
                        "keyword_score": match.keyword_score,
                        "combined_score": match.combined_score,
                        "rerank_score": match.rerank_score,
                    }
                    for index, match in enumerate(reranked_matches, start=1)
                ],
                "retrieval_strategy": "hybrid_chunk_rerank",
            }
            
            for token in self.answer_generator.answer_stream(question, context, model_name):
                yield {
                    "type": "content",
                    "text": token
                }
            return

        page_matches = self.repository.search_pages(self.context.organization_id, pdf_id, question_embedding, match_count)
        if not page_matches:
            yield {
                "type": "metadata",
                "matches": [],
                "sources": [],
                "retrieval_strategy": "hybrid_chunk_rerank",
            }
            yield {
                "type": "content",
                "text": "I couldn't find any relevant information in the PDF to answer your question."
            }
            return

        context = "\n\n".join(f"[S{index}] Page {match.page_number}\n{match.text}" for index, match in enumerate(page_matches, start=1))
        yield {
            "type": "metadata",
            "matches": [
                {
                    "answer": match.text,
                    "page_number": match.page_number,
                    "pdf_id": str(match.pdf_id),
                    "similarity": match.similarity,
                }
                for match in page_matches
            ],
            "sources": [],
            "retrieval_strategy": "legacy_page_fallback",
        }
        
        for token in self.answer_generator.answer_stream(question, context, model_name):
            yield {
                "type": "content",
                "text": token
            }
