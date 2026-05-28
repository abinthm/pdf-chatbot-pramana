import re

from app.domain.chunking import PageText
from app.domain.extraction import DocumentBlock


class BaselineStructuredExtractor:
    def build_blocks(self, pages: list[PageText]) -> list[DocumentBlock]:
        blocks: list[DocumentBlock] = []
        section_stack: list[str] = []
        sort_order = 0

        for page in pages:
            for paragraph in self._split_paragraphs(page.text):
                block_type = self._classify(paragraph)
                if block_type == "heading":
                    section_stack = self._updated_section_stack(section_stack, paragraph)
                    section_path = " > ".join(section_stack)
                else:
                    section_path = " > ".join(section_stack) if section_stack else None

                blocks.append(
                    DocumentBlock(
                        page_number=page.page_number,
                        sort_order=sort_order,
                        block_type=block_type,
                        section_path=section_path,
                        text=paragraph,
                        metadata={"extractor": "baseline_ocr_structure"},
                    )
                )
                sort_order += 1
        return blocks

    def _split_paragraphs(self, text: str) -> list[str]:
        normalized = re.sub(r"\r\n?", "\n", text or "")
        paragraphs = [part.strip() for part in re.split(r"\n\s*\n+", normalized) if part.strip()]
        if paragraphs:
            return paragraphs
        return [line.strip() for line in normalized.splitlines() if line.strip()]

    def _classify(self, text: str) -> str:
        stripped = text.strip()
        if self._looks_like_table(stripped):
            return "table"
        if self._looks_like_heading(stripped):
            return "heading"
        if re.match(r"^(\d+[\).\s]|[-*•])\s+", stripped):
            return "list_item"
        return "paragraph"

    def _looks_like_heading(self, text: str) -> bool:
        if len(text) > 140 or text.endswith("."):
            return False
        if re.match(r"^(\d+(\.\d+)*\.?\s+|[A-Z][A-Z0-9\s:-]{4,})", text):
            return True
        words = text.split()
        if 1 <= len(words) <= 10 and sum(word[:1].isupper() for word in words) >= max(1, len(words) // 2):
            return True
        return False

    def _looks_like_table(self, text: str) -> bool:
        lines = [line for line in text.splitlines() if line.strip()]
        if len(lines) < 2:
            return False
        pipe_rows = sum(1 for line in lines if "|" in line)
        spaced_rows = sum(1 for line in lines if len(re.split(r"\s{2,}", line.strip())) >= 3)
        return pipe_rows >= 2 or spaced_rows >= 2

    def _updated_section_stack(self, current: list[str], heading: str) -> list[str]:
        clean_heading = re.sub(r"\s+", " ", heading).strip()
        level = 1
        match = re.match(r"^(\d+(?:\.\d+)*)", clean_heading)
        if match:
            level = min(match.group(1).count(".") + 1, 4)
        elif clean_heading.isupper():
            level = 1
        elif len(clean_heading.split()) <= 5:
            level = min(len(current) + 1, 3)
        return [*current[: level - 1], clean_heading]
