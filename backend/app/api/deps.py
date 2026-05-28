from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.domain.auth import RequestContext
from app.infrastructure.repositories.auth import AuthRepository
from app.infrastructure.repositories.documents import DocumentRepository
from app.services.chat_service import ChatService
from app.services.document_service import DocumentService


def get_repository(db: Annotated[Session, Depends(get_db)]) -> DocumentRepository:
    return DocumentRepository(db)


def get_request_context(
    settings: Annotated[Settings, Depends(get_settings)],
    db: Annotated[Session, Depends(get_db)],
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> RequestContext:
    auth_repository = AuthRepository(db)

    if x_api_key:
        api_key = auth_repository.get_api_key(x_api_key)
        if not api_key:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key.")
        auth_repository.mark_api_key_used(api_key)
        db.commit()
        return RequestContext(
            organization_id=api_key.organization_id,
            organization_slug=api_key.organization.slug,
            api_key_id=api_key.id,
        )

    if settings.auth_required:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing X-API-Key header.")

    organization = auth_repository.get_or_create_organization(
        settings.default_organization_name,
        settings.default_organization_slug,
    )
    db.commit()
    return RequestContext(organization_id=organization.id, organization_slug=organization.slug)


def get_document_service(
    settings: Annotated[Settings, Depends(get_settings)],
    repository: Annotated[DocumentRepository, Depends(get_repository)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> DocumentService:
    return DocumentService(settings, repository, context)


def get_chat_service(
    settings: Annotated[Settings, Depends(get_settings)],
    repository: Annotated[DocumentRepository, Depends(get_repository)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> ChatService:
    return ChatService(settings, repository, context)
