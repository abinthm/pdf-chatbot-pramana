from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class RequestContext:
    organization_id: UUID
    organization_slug: str
    api_key_id: UUID | None = None
