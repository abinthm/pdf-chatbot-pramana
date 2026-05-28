import argparse
import secrets

from app.core.security import hash_api_key
from app.db.models import ApiKey
from app.db.session import SessionLocal
from app.infrastructure.repositories.auth import AuthRepository


def main() -> None:
    parser = argparse.ArgumentParser(description="Create an organization API key.")
    parser.add_argument("--org-name", default="Local Development")
    parser.add_argument("--org-slug", default="local-dev")
    parser.add_argument("--key-name", default="default")
    parser.add_argument("--api-key", default=None, help="Optional raw API key. A secure key is generated if omitted.")
    args = parser.parse_args()

    raw_key = args.api_key or f"pcp_{secrets.token_urlsafe(32)}"
    with SessionLocal() as db:
        auth_repository = AuthRepository(db)
        organization = auth_repository.get_or_create_organization(args.org_name, args.org_slug)
        api_key = ApiKey(
            organization_id=organization.id,
            name=args.key_name,
            key_hash=hash_api_key(raw_key),
        )
        db.add(api_key)
        db.commit()
        print(f"organization_id={organization.id}")
        print(f"api_key_id={api_key.id}")
        print(f"api_key={raw_key}")


if __name__ == "__main__":
    main()
