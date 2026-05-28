from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_api_key
from app.db.models import ApiKey, Organization


class AuthRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_organization_by_slug(self, slug: str) -> Organization | None:
        return self.db.scalar(select(Organization).where(Organization.slug == slug))

    def get_or_create_organization(self, name: str, slug: str) -> Organization:
        organization = self.get_organization_by_slug(slug)
        if organization:
            return organization
        organization = Organization(name=name, slug=slug)
        self.db.add(organization)
        self.db.flush()
        return organization

    def get_api_key(self, api_key: str) -> ApiKey | None:
        key_hash = hash_api_key(api_key)
        return self.db.scalar(select(ApiKey).where(ApiKey.key_hash == key_hash, ApiKey.is_active.is_(True)))

    def mark_api_key_used(self, api_key: ApiKey) -> None:
        api_key.last_used_at = datetime.now(timezone.utc)
