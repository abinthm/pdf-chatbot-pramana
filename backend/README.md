# PDF Chatbot Backend

## Phase 1 Production Overhaul

The backend has been moved into a clean architecture layout under `app/`.
Postgres is now the relational/vector system of record through SQLAlchemy,
`pgvector`, and Alembic migrations. Supabase is currently retained as object
storage behind an adapter so it can be replaced later without touching the API
or business services.

Run local Postgres and Redis:
```bash
docker compose up -d postgres redis
```

Install dependencies:
```bash
pip install -r requirements.txt
```

Apply migrations:
```bash
alembic upgrade head
```

Optional: create an API key for an organization:
```bash
python -m app.cli.create_api_key --org-name "Acme" --org-slug acme --key-name "dev"
```

Use the printed key on protected API calls:
```bash
curl -H "X-API-Key: <printed-key>" http://localhost:8000/pdfs/
```

For local development, `AUTH_REQUIRED=false` allows requests without
`X-API-Key`; they are scoped to the `local-dev` organization. Set
`AUTH_REQUIRED=true` before exposing the service.

Run the API:
```bash
uvicorn main:app --reload --port 8000
```

Run the PDF processing worker in a second terminal:
```bash
python -m app.worker
```

Current compatibility routes:
- `POST /upload_pdf/`
- `GET /pdfs/`
- `GET /pdfs/{pdf_id}`
- `POST /pdfs/{pdf_id}/retry`
- `POST /pdfs/{pdf_id}/reindex`
- `POST /ask/`
- `GET /health`

Upload behavior changed in Phase 2: `POST /upload_pdf/` now stores the
original PDF, creates a database record, enqueues OCR/embedding work, and
returns immediately with `status="queued"` plus `job_id`. Poll
`GET /pdfs/{pdf_id}` until `status="ready"` before calling `/ask/`.

Phase 3 adds tenant scoping and operational guardrails:
- `X-API-Key` authentication mapped to organizations.
- All document APIs are scoped to the caller organization.
- `X-Request-ID` is returned on responses and included in structured logs.
- Basic per-minute rate limiting is enabled through `RATE_LIMIT_PER_MINUTE`.

Phase 4 adds ingestion hardening:
- Pass `Idempotency-Key` on `POST /upload_pdf/` to make repeated upload attempts return the same document instead of creating duplicates.
- Processing jobs use RQ retry policy plus database attempt tracking.
- Failed jobs move to `failed` or `retry_exhausted` with `error_message`.
- Retry a recoverable failed document with `POST /pdfs/{pdf_id}/retry`.
- Storage uploads use retry logic and upsert for worker-generated assets so reprocessing is safe.

Retrieval Engine 2.0 adds:
- `pdf_chunks` as the primary retrieval table.
- Semantic-ish paragraph chunking with overlap.
- Chunk embeddings plus Postgres full-text search.
- Hybrid vector/keyword retrieval with lightweight reranking.
- Source/citation metadata in `/ask/` responses.
- Legacy page retrieval fallback for older documents without chunks.

Document Intelligence 2.0 adds:
- `pdf_blocks` as a structured layer between raw OCR pages and retrieval chunks.
- Baseline OCR structure detection for headings, paragraphs, list items, and table-like blocks.
- Section paths preserved into chunks and citations.
- Table-like blocks are kept intact during chunking where possible.
- Extraction provider contracts so Docling, Unstructured, LlamaParse, or cloud Document AI can be added as adapters.

Reindex an older ready document into chunk retrieval:
```bash
curl -X POST http://localhost:8000/pdfs/<pdf_id>/reindex \
  -H "X-API-Key: <key>"
```

Run a small retrieval evaluation:
```bash
python -m app.cli.evaluate_retrieval evals/example_retrieval_eval.json --org-slug local-dev
```

See `ARCHITECTURE.md` for the phase plan.

---

# Legacy Notes (FastAPI + Supabase Storage + Vision OCR + Gemini)

Backend service that ingests PDFs, OCRs pages via Google Cloud Vision, builds semantic embeddings with SentenceTransformers, stores assets and vectors in Supabase, and answers questions using RAG with Google Gemini.

## Features

- **PDF ingest**: Upload a PDF, convert to page images (PyMuPDF), OCR each page (Vision API)
- **Vector store**: Create a 384‑dim embedding per page with `all-MiniLM-L6-v2` and store in Supabase
- **RAG QA**: Retrieve top‑k similar pages with a SQL RPC, then synthesize an answer with Gemini
- **Cloud storage**: All PDFs, images, and OCR text files stored in Supabase Storage buckets
- **CORS enabled**: Ready to be called from a browser frontend

## Architecture

- `main.py`: FastAPI app, upload and ask endpoints, OCR + embed pipeline, Supabase integration
- `pdf2img.py`: PDF → images using PyMuPDF
- `visionOcr.py`: Google Vision client wrapper for text extraction
- `txt2pdf.py`: Utility to combine multiple `.txt` files into a single PDF (offline tool)
- `vector_search.sql`: SQL to create the `match_embeddings` RPC using `pgvector`

Data flow for `/upload_pdf/`:
1) Upload PDF → Supabase Storage bucket `pdfs/<pdf_id>/<filename>` and row in `pdfs` table
2) Download back locally → render images to `images/<pdf_id>/page_XXX.jpg`
3) OCR each image → write `page_XXX_text.txt` → upload to `pdftxt/<pdf_id>/`
4) Embed OCR text with `all-MiniLM-L6-v2` (384 dims) → insert into `embeddings` table

Data flow for `/ask/`:
1) Embed the question → call Supabase RPC `match_embeddings`
2) Collect top matches’ text → call Gemini (`models/gemini-2.5-flash`, fallback to `flash-lite`) to draft the final answer

## Requirements

- Python 3.11+
- Supabase project with Storage and Postgres (pgvector extension)
- Google Cloud Vision API credentials (JSON)
- Gemini API key

Install deps:
```bash
pip install -r requirements.txt
```

## Environment variables

Create a `.env` next to `main.py` (values are required):
```bash
SUPABASE_URL=...                 # e.g. https://xyzcompany.supabase.co
SUPABASE_KEY=...                 # service role or anon key with needed perms
GEMINI_API_KEY=...               # Google Generative AI key
VISION_CREDENTIALS_PATH=...      # Either a file path OR the JSON contents
```

About `VISION_CREDENTIALS_PATH`:
- The app accepts either a path to the JSON file or the raw JSON string itself.
- If JSON is provided, a temporary credentials file is created at runtime.

## Supabase setup

1) Enable `pgvector` in your database and create the RPC:
```sql
-- vector_search.sql
create extension if not exists vector;

create or replace function match_embeddings(
    query_embedding vector(384),
    match_pdf_id uuid,
    match_count int default 3
)
returns table(
    id uuid,
    pdf_id uuid,
    page_number int,
    text text,
    embedding vector(384),
    similarity float
) language plpgsql as $$
begin
    return query
    select
        e.id,
        e.pdf_id,
        e.page_number,
        e.text,
        e.embedding,
        1 - (e.embedding <#> query_embedding) as similarity
    from embeddings e
    where e.pdf_id = match_pdf_id
    order by e.embedding <#> query_embedding
    limit match_count;
end;
$$;
```

2) Create tables (example schema):
```sql
-- pdfs table: stores metadata and storage path
create table if not exists pdfs (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  upload_date timestamptz not null,
  storage_path text
);

-- embeddings table: one row per page of OCR text
create table if not exists embeddings (
  id uuid primary key default gen_random_uuid(),
  pdf_id uuid references pdfs(id) on delete cascade,
  page_number int,
  text text,
  embedding vector(384)
);
```

3) Create Storage buckets:
- `pdfs` for original PDFs
- `pdfimg` for rendered page images
- `pdftxt` for OCR text files

Ensure the API key used has permissions to read/write these buckets and to call the RPC.

## Run locally

```bash
uvicorn main:app --reload --port 8000
```

Open `http://localhost:8000` for a simple index. Interactive docs at `http://localhost:8000/docs`.

## API

- `GET /` → basic info and available endpoints
- `GET /debug/storage` → quick checks for bucket listing capability
- `GET /test-supabase` → tests DB select and RPC call with a dummy embedding
- `POST /upload_pdf/` (multipart/form-data)
  - field: `file` (PDF). Max size effectively limited by Supabase plan (free ≈ 50 MB per file). The service validates and surfaces friendly errors for size limits.
  - response: `{ pdf_id, storage_path, uploaded_images[], uploaded_texts[] }`
- `POST /ask/` (application/json)
  - body: `{ "question": str, "pdf_id": uuid, "match_count"?: int=3, "gemini_model"?: str="models/gemini-2.5-flash" }`
  - response: `{ "rag_answer": str, "matches": [{ text as answer, page_number, similarity, ... }] }`

Example requests
```bash
# Upload a PDF
curl -X POST "http://localhost:8000/upload_pdf/" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@/path/to/file.pdf"

# Ask a question (replace <PDF_ID>)
curl -X POST "http://localhost:8000/ask/" \
  -H "Content-Type: application/json" \
  -d '{"question":"What is the key finding?","pdf_id":"<PDF_ID>","match_count":3}'
```

## Implementation details

- OCR: `visionOcr.ImageTextExtractor` sets `GOOGLE_APPLICATION_CREDENTIALS` and uses `text_detection`
- PDF rendering: `pdf2img.convert_pdf_to_images` with PyMuPDF at configurable DPI (default 300)
- Embeddings: `SentenceTransformer('all-MiniLM-L6-v2')` → 384 dims, consistent with SQL schema
- Gemini: `google-generativeai` with model `models/gemini-2.5-flash`, fallback to `flash-lite` on quota errors
- Error handling: graceful JSON errors for storage failures, file too large (413), RPC errors, and AI quota

## Windows notes

- Paths in logs and examples use Windows; forward slashes also work.
- For very large PDFs, local temp files are created in the project directory and removed after processing.

## Troubleshooting

- Use `GET /debug/storage` to verify Storage bucket access
- Use `GET /test-supabase` to verify DB connectivity and RPC availability
- Ensure `VISION_CREDENTIALS_PATH` is valid (path or JSON). If JSON, verify it is not truncated.
- If embeddings fail to insert, confirm the `embeddings` table exists and vector column is `vector(384)`
- If `upload_pdf` returns 413, reduce file size or upgrade Supabase plan

## Utilities

- `txt2pdf.py`: command‑line tool to merge `.txt` files into a PDF. Run directly:
```bash
python txt2pdf.py
```

## License

MIT
