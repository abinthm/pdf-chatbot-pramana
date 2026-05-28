from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Header, HTTPException, UploadFile, status

from app.api.deps import get_document_service
from app.schemas.documents import PdfListResponse, PdfStatusResponse, UploadPdfResponse
from app.services.document_service import DocumentService

router = APIRouter(tags=["documents"])


@router.post("/upload_pdf/", response_model=UploadPdfResponse)
async def upload_pdf(
    service: Annotated[DocumentService, Depends(get_document_service)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
    webhook_url: str | None = None,
    file: UploadFile = File(...),
) -> dict:
    try:
        return await service.ingest_pdf(file, idempotency_key=idempotency_key, webhook_url=webhook_url)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except OverflowError as exc:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.get("/pdfs/", response_model=PdfListResponse)
def list_pdfs(service: Annotated[DocumentService, Depends(get_document_service)]) -> dict:
    return {"items": service.list_pdfs()}


@router.get("/pdfs/{pdf_id}", response_model=PdfStatusResponse)
def get_pdf_status(
    pdf_id: UUID,
    service: Annotated[DocumentService, Depends(get_document_service)],
) -> dict:
    try:
        return service.get_status(pdf_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/pdfs/{pdf_id}/retry", response_model=UploadPdfResponse)
def retry_pdf_processing(
    pdf_id: UUID,
    service: Annotated[DocumentService, Depends(get_document_service)],
) -> dict:
    try:
        return service.retry_processing(pdf_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/pdfs/{pdf_id}/reindex", response_model=UploadPdfResponse)
def reindex_pdf(
    pdf_id: UUID,
    service: Annotated[DocumentService, Depends(get_document_service)],
) -> dict:
    try:
        return service.reindex_document(pdf_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
