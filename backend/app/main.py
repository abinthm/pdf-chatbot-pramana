from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import chat, documents, health
from app.core.logging import configure_logging
from app.core.config import get_settings
from app.middleware import RateLimitMiddleware, RequestLoggingMiddleware


def create_app() -> FastAPI:
    configure_logging()
    settings = get_settings()
    app = FastAPI(title=settings.app_name, version=settings.app_version, debug=settings.app_debug)

    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(RateLimitMiddleware, settings=settings)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    app.include_router(documents.router)
    app.include_router(chat.router)

    from fastapi.staticfiles import StaticFiles
    from pathlib import Path
    storage_path = Path("data/storage")
    storage_path.mkdir(parents=True, exist_ok=True)
    app.mount("/static", StaticFiles(directory=str(storage_path)), name="static")

    @app.get("/")
    def root() -> dict:
        return {
            "message": settings.app_name,
            "version": settings.app_version,
            "endpoints": {
                "upload_pdf": "/upload_pdf/",
                "list_pdfs": "/pdfs/",
                "pdf_status": "/pdfs/{pdf_id}",
                "retry_pdf": "/pdfs/{pdf_id}/retry",
                "reindex_pdf": "/pdfs/{pdf_id}/reindex",
                "ask_question": "/ask/",
                "health": "/health",
            },
        }

    return app


app = create_app()
