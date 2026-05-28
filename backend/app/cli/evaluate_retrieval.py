import argparse
import json
from uuid import UUID

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.domain.auth import RequestContext
from app.infrastructure.repositories.auth import AuthRepository
from app.infrastructure.repositories.documents import DocumentRepository
from app.services.chat_service import ChatService


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a small retrieval/answer quality evaluation set.")
    parser.add_argument("eval_file", help="JSON file with questions and expected pages/chunks.")
    parser.add_argument("--org-slug", default="local-dev")
    args = parser.parse_args()

    with open(args.eval_file, "r", encoding="utf-8") as file:
        cases = json.load(file)

    settings = get_settings()
    with SessionLocal() as db:
        auth_repository = AuthRepository(db)
        organization = auth_repository.get_organization_by_slug(args.org_slug)
        if not organization:
            raise SystemExit(f"Organization not found: {args.org_slug}")

        service = ChatService(
            settings,
            DocumentRepository(db),
            RequestContext(organization_id=organization.id, organization_slug=organization.slug),
        )

        results = []
        for case in cases:
            response = service.ask(
                case["question"],
                UUID(case["pdf_id"]),
                case.get("match_count", 5),
                case.get("gemini_model"),
            )
            expected_pages = set(case.get("expected_pages", []))
            returned_pages = {
                source["page_start"]
                for source in response.get("sources", [])
            } | {
                source["page_end"]
                for source in response.get("sources", [])
            }
            hit = bool(expected_pages & returned_pages) if expected_pages else None
            results.append(
                {
                    "question": case["question"],
                    "pdf_id": case["pdf_id"],
                    "retrieval_strategy": response.get("retrieval_strategy"),
                    "expected_pages": sorted(expected_pages),
                    "returned_pages": sorted(returned_pages),
                    "page_hit": hit,
                    "answer": response.get("rag_answer"),
                }
            )

    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
