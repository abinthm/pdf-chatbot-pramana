# Backend Architecture

Phase 1 established the production spine without changing the public API paths.
Phase 2 moves expensive PDF processing into a Redis-backed worker queue.
Phase 3 adds organization-scoped access, API keys, request tracing, structured
logs, and rate limiting.
Phase 4 hardens ingestion with idempotency, storage retries, and controlled
job recovery.
Retrieval Engine 2.0 upgrades the intelligence pipeline from page-level vector
search to chunk-level hybrid retrieval with citations.
Document Intelligence 2.0 adds a structured block layer for headings, tables,
lists, paragraphs, section paths, and future coordinates.

## Layers

- `app/api`: FastAPI routers and request/response schemas only.
- `app/services`: application use cases such as PDF ingestion and question answering.
- `app/domain`: small domain objects and contracts.
- `app/infrastructure`: adapters for Postgres, Supabase Storage, PDF rendering, OCR, embeddings, and Gemini.
- `app/db`: SQLAlchemy models, engine, and session lifecycle.
- `alembic`: database migrations for Postgres and `pgvector`.

## Current Decisions

- Postgres is the system of record for documents, pages, OCR text, and vectors.
- Supabase is currently retained only as object storage. It can be swapped later behind the storage adapter.
- Ingestion remains synchronous for compatibility. Phase 2 should move OCR and embedding work into a job queue.
- Upload requests now enqueue OCR and embedding work through Redis/RQ.
- Document readiness is tracked in Postgres with `queued`, `processing`, `ready`, and `failed` states.
- `organizations` own documents and API keys.
- API routes resolve a `RequestContext` from `X-API-Key`; local development can fall back to `local-dev`.
- Repository queries enforce organization scope for list, status, and chat retrieval.
- `Idempotency-Key` prevents duplicate document creation during upload retries.
- Worker jobs are idempotent for already-ready documents and use durable attempt counters.
- Failed processing can be requeued explicitly while preserving organization scope.
- `pdf_pages` stores raw OCR text per page.
- `pdf_blocks` stores extracted structural units with type, section path, and future bbox metadata.
- `pdf_chunks` stores retrieval units with embeddings, full-text vectors, token counts, and page ranges.
- `/ask/` retrieves chunk candidates, reranks them, builds cited context labels, and returns source metadata including section/block context.
- Older documents can be reindexed through `POST /pdfs/{pdf_id}/reindex`.
- Endpoint paths remain `/upload_pdf/`, `/pdfs/`, and `/ask/` so the frontend can keep working during the overhaul.

## Phase Plan

1. Clean architecture, Postgres models, Alembic, and compatibility routes. Done.
2. Background job queue for PDF processing with status/progress endpoints. Done.
3. Production auth, tenant boundaries, RBAC, rate limits, request IDs, and structured logs. In progress: API-key org scope done; full RBAC still pending.
4. Storage abstraction hardening, retries, idempotency, and dead-letter handling. In progress: idempotency, retries, and recovery done; external dead-letter dashboard still pending.
5. Retrieval Engine 2.0, citations, provider contracts, and lightweight eval harness. Done.
6. Document Intelligence 2.0 with structured blocks and section-aware chunking. Done.
5. Evaluation harness for retrieval quality and answer faithfulness.
6. Deployment packaging with Docker, CI, migrations, smoke tests, and observability.
