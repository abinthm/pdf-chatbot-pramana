import logging
import re
import time
from pathlib import Path

import httpx

from app.domain.extraction import DocumentBlock

logger = logging.getLogger(__name__)


class LlamaParseExtractor:
    def __init__(self, api_key: str | None) -> None:
        if not api_key:
            raise RuntimeError("LLAMAPARSE_API_KEY is required for LlamaParse layout extraction.")
        self.api_key = api_key
        self.base_url = "https://api.llamaindex.ai/v1/parsing"
        self.headers = {"Authorization": f"Bearer {self.api_key}"}

    def parse_pdf_to_blocks(self, pdf_path: Path) -> list[DocumentBlock]:
        # 1. Upload PDF
        upload_url = f"{self.base_url}/upload"
        logger.info(f"Uploading PDF {pdf_path.name} to LlamaParse...")

        with pdf_path.open("rb") as f:
            files = {"file": (pdf_path.name, f, "application/pdf")}
            data = {"language": "en", "result_type": "markdown"}
            response = httpx.post(upload_url, headers=self.headers, files=files, data=data, timeout=60.0)
            response.raise_for_status()
            job_id = response.json()["id"]

        logger.info(f"PDF uploaded. LlamaParse Job ID: {job_id}. Polling status...")

        # 2. Poll job status
        status_url = f"{self.base_url}/job/{job_id}"
        attempts = 0
        max_attempts = 60  # 10 minutes max
        while attempts < max_attempts:
            status_response = httpx.get(status_url, headers=self.headers, timeout=10.0)
            status_response.raise_for_status()
            status_data = status_response.json()
            status = status_data.get("status")

            if status == "SUCCESS":
                logger.info(f"LlamaParse Job {job_id} processed successfully.")
                break
            elif status == "ERROR":
                raise RuntimeError(f"LlamaParse parsing failed: {status_data.get('error_message')}")

            logger.debug(f"Job {job_id} status: {status}. Waiting 10s...")
            time.sleep(10.0)
            attempts += 1
        else:
            raise TimeoutError(f"LlamaParse parsing job {job_id} timed out.")

        # 3. Retrieve JSON result (explicit page-by-page markdown)
        result_url = f"{self.base_url}/job/{job_id}/result/json"
        result_response = httpx.get(result_url, headers=self.headers, timeout=60.0)
        result_response.raise_for_status()
        result_data = result_response.json()

        return self._build_blocks_from_json(result_data)

    def _build_blocks_from_json(self, result_data: dict) -> list[DocumentBlock]:
        blocks: list[DocumentBlock] = []
        section_stack: list[str] = []
        sort_order = 0

        pages = result_data.get("pages", [])
        for page in pages:
            page_number = page.get("page", 1)
            markdown_content = page.get("markdown", "")

            for paragraph in self._split_paragraphs(markdown_content):
                block_type = self._classify(paragraph)
                if block_type == "heading":
                    section_stack = self._updated_section_stack(section_stack, paragraph)
                    section_path = " > ".join(section_stack)
                else:
                    section_path = " > ".join(section_stack) if section_stack else None

                blocks.append(
                    DocumentBlock(
                        page_number=page_number,
                        sort_order=sort_order,
                        block_type=block_type,
                        section_path=section_path,
                        text=paragraph,
                        metadata={"extractor": "llamaparse_layout_structure"},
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
        # Markdown heading match (e.g. # Heading)
        if re.match(r"^#{1,6}\s+", stripped):
            return "heading"
        # Markdown table row match (starts and ends with pipe, or has multiple pipes)
        if stripped.startswith("|") and stripped.endswith("|") and stripped.count("|") >= 2:
            return "table"
        # Markdown list item match
        if re.match(r"^(\d+[\).\s]|[-*•])\s+", stripped):
            return "list_item"
        return "paragraph"

    def _updated_section_stack(self, current: list[str], heading: str) -> list[str]:
        # Extract title from markdown heading (remove # characters)
        clean_heading = re.sub(r"^#+\s+", "", heading).strip()
        match = re.match(r"^(#+)", heading)
        level = len(match.group(1)) if match else 1
        level = min(level, 4)
        return [*current[: level - 1], clean_heading]
