import json
import os
import tempfile
from pathlib import Path

def prepare_google_credentials(credentials_path_or_json: str) -> str:
    try:
        json.loads(credentials_path_or_json)
    except (TypeError, json.JSONDecodeError):
        if Path(credentials_path_or_json).exists():
            return credentials_path_or_json
        raise FileNotFoundError(f"Credentials file not found: {credentials_path_or_json}")

    temp_file = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False)
    temp_file.write(credentials_path_or_json)
    temp_file.close()
    return temp_file.name


class GoogleVisionOcr:
    def __init__(self, credentials_path_or_json: str | None) -> None:
        from google.cloud import vision

        if not credentials_path_or_json:
            raise RuntimeError("VISION_CREDENTIALS_PATH is required for OCR.")
        credentials_file = prepare_google_credentials(credentials_path_or_json)
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = credentials_file
        self.client = vision.ImageAnnotatorClient()
        self.vision = vision

    def extract_text(self, image_path: Path) -> str:
        content = image_path.read_bytes()
        response = self.client.text_detection(image=self.vision.Image(content=content))
        if response.error.message:
            raise RuntimeError(response.error.message)
        if not response.text_annotations:
            return ""
        return response.text_annotations[0].description
