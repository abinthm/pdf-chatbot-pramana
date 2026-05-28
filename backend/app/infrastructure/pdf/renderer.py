from pathlib import Path

import fitz
from PIL import Image


class PdfRenderer:
    def __init__(self, dpi: int = 300) -> None:
        self.dpi = dpi

    def render_to_images(self, pdf_path: Path, output_dir: Path) -> list[Path]:
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        output_dir.mkdir(parents=True, exist_ok=True)
        image_paths: list[Path] = []
        with fitz.open(pdf_path) as document:
            for page_index in range(len(document)):
                page = document[page_index]
                pix = page.get_pixmap(matrix=fitz.Matrix(self.dpi / 72, self.dpi / 72))
                filename = output_dir / f"page_{page_index + 1:03d}.jpg"
                Image.frombytes("RGB", (pix.width, pix.height), pix.samples).save(filename, "JPEG")
                image_paths.append(filename)
        return image_paths
