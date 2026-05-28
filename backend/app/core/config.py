from functools import lru_cache
from typing import Annotated

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "PDF Chatbot Backend"
    app_version: str = "2.0.0"
    app_debug: bool = False
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    database_url: Annotated[
        str,
        Field(description="SQLAlchemy URL, e.g. postgresql+psycopg://user:pass@host:5432/db"),
    ] = "postgresql+psycopg://postgres:postgres@localhost:5432/pdf_chatbot"

    supabase_url: str | None = None
    supabase_key: str | None = None
    storage_backend: str = "supabase"
    azure_storage_connection_string: str | None = None
    extraction_provider: str = "baseline"
    llamaparse_api_key: str | None = None

    vision_credentials_path: str | None = None
    gemini_api_key: str | None = None
    gemini_model: str = "models/gemini-2.5-flash"
    gemini_fallback_model: str = "models/gemini-2.5-flash-lite"

    embedding_model_name: str = "all-MiniLM-L6-v2"
    embedding_dimensions: int = 384
    reranker_model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    upload_max_mb: int = 50
    pdf_render_dpi: int = 300
    redis_url: str = "redis://localhost:6379/0"
    queue_name: str = "pdf-processing"
    auth_required: bool = False
    default_organization_slug: str = "local-dev"
    default_organization_name: str = "Local Development"
    default_api_key: str | None = None
    rate_limit_per_minute: int = 120

    bucket_pdfs: str = "pdfs"
    bucket_images: str = "pdfimg"
    bucket_text: str = "pdftxt"


@lru_cache
def get_settings() -> Settings:
    return Settings()
