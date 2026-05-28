import re

from app.domain.chunking import PageText, TextChunk
from app.domain.extraction import DocumentBlock


class SemanticTextChunker:
    def __init__(self, target_tokens: int = 450, overlap_tokens: int = 80) -> None:
        self.target_tokens = target_tokens
        self.overlap_tokens = overlap_tokens

    def chunk_pages(self, pages: list[PageText]) -> list[TextChunk]:
        units: list[tuple[int, str]] = []
        for page in pages:
            for paragraph in self._split_paragraphs(page.text):
                units.append((page.page_number, paragraph))

        chunks: list[TextChunk] = []
        buffer: list[tuple[int, str]] = []
        buffer_tokens = 0

        for page_number, paragraph in units:
            paragraph_tokens = self._count_tokens(paragraph)
            if buffer and buffer_tokens + paragraph_tokens > self.target_tokens:
                chunks.append(self._build_chunk(len(chunks), buffer))
                buffer = self._overlap_buffer(buffer)
                buffer_tokens = sum(self._count_tokens(text) for _, text in buffer)

            buffer.append((page_number, paragraph))
            buffer_tokens += paragraph_tokens

        if buffer:
            chunks.append(self._build_chunk(len(chunks), buffer))
        return chunks

    def chunk_blocks(self, blocks: list[DocumentBlock]) -> list[TextChunk]:
        chunks: list[TextChunk] = []
        buffer: list[DocumentBlock] = []
        buffer_tokens = 0

        for block in blocks:
            block_text = self._block_text(block)
            block_tokens = self._count_tokens(block_text)
            if block.block_type == "table" and buffer:
                chunks.append(self._build_block_chunk(len(chunks), buffer))
                buffer = []
                buffer_tokens = 0

            if buffer and buffer_tokens + block_tokens > self.target_tokens:
                chunks.append(self._build_block_chunk(len(chunks), buffer))
                buffer = self._overlap_blocks(buffer)
                buffer_tokens = sum(self._count_tokens(self._block_text(item)) for item in buffer)

            buffer.append(block)
            buffer_tokens += block_tokens

            if block.block_type == "table":
                chunks.append(self._build_block_chunk(len(chunks), buffer))
                buffer = []
                buffer_tokens = 0

        if buffer:
            chunks.append(self._build_block_chunk(len(chunks), buffer))
        return chunks

    def _split_paragraphs(self, text: str) -> list[str]:
        normalized = re.sub(r"\r\n?", "\n", text or "")
        parts = [part.strip() for part in re.split(r"\n\s*\n+", normalized) if part.strip()]
        if parts:
            return parts
        fallback = normalized.strip()
        return [fallback] if fallback else []

    def _count_tokens(self, text: str) -> int:
        return len(re.findall(r"\S+", text))

    def _build_chunk(self, chunk_index: int, items: list[tuple[int, str]]) -> TextChunk:
        text = "\n\n".join(item_text for _, item_text in items).strip()
        pages = [page_number for page_number, _ in items]
        return TextChunk(
            chunk_index=chunk_index,
            page_start=min(pages),
            page_end=max(pages),
            text=text,
            token_count=self._count_tokens(text),
        )

    def _overlap_buffer(self, items: list[tuple[int, str]]) -> list[tuple[int, str]]:
        overlap: list[tuple[int, str]] = []
        token_total = 0
        for item in reversed(items):
            token_total += self._count_tokens(item[1])
            overlap.insert(0, item)
            if token_total >= self.overlap_tokens:
                break
        return overlap

    def _block_text(self, block: DocumentBlock) -> str:
        if block.section_path and block.block_type != "heading":
            return f"Section: {block.section_path}\n{block.text}"
        return block.text

    def _build_block_chunk(self, chunk_index: int, blocks: list[DocumentBlock]) -> TextChunk:
        text = "\n\n".join(self._block_text(block) for block in blocks).strip()
        pages = [block.page_number for block in blocks]
        section_path = next((block.section_path for block in reversed(blocks) if block.section_path), None)
        block_types = tuple(sorted({block.block_type for block in blocks}))
        return TextChunk(
            chunk_index=chunk_index,
            page_start=min(pages),
            page_end=max(pages),
            text=text,
            token_count=self._count_tokens(text),
            section_path=section_path,
            block_types=block_types,
        )

    def _overlap_blocks(self, blocks: list[DocumentBlock]) -> list[DocumentBlock]:
        overlap: list[DocumentBlock] = []
        token_total = 0
        for block in reversed(blocks):
            if block.block_type == "table":
                break
            token_total += self._count_tokens(self._block_text(block))
            overlap.insert(0, block)
            if token_total >= self.overlap_tokens:
                break
        return overlap
