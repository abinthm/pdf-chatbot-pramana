## PDF Chatbot (Frontend)

Modern React + TypeScript frontend for chatting with uploaded PDF documents. Users can upload PDFs, see a list of documents, and start a chat where answers are grounded in the PDF content. The UI supports dark mode, model selection for Gemini, and displays cited page text and preview images (via Supabase Storage).

### Key Features
- **PDF upload**: Drag-and-drop or file picker with progress and error handling
- **Documents list**: Shows uploaded PDFs with metadata and quick access to chat
- **Chat interface**: Conversational UI with Markdown rendering, model selector, and streaming-like loading state
- **Citations**: Displays page numbers, optional page text excerpts, and page preview images from Supabase Storage
- **Dark mode**: System preference aware and persisted in `localStorage`
- **Configurable backend**: Vite proxy for local dev; all endpoints configurable via environment variables

## Tech Stack
- React 18 + TypeScript
- Vite 5
- Tailwind CSS 3
- ESLint (TypeScript + React hooks rules)
- lucide-react (icons)
- react-markdown + remark-gfm (render bot responses)
- Supabase JS client (public URLs for page images)

## Getting Started

### Prerequisites
- Node.js 18+ (LTS recommended)

### Install
```bash
npm install
```

### Development
```bash
npm run dev
```
This starts the Vite dev server and proxies API calls beginning with `/api` to the backend configured in `vite.config.ts` (see Proxy section below).

### Build and Preview
```bash
npm run build
npm run preview
```

## Environment Configuration

All configuration is read at build time from Vite env vars. Create a `.env` file in the project root (same folder as `package.json`) if needed.

Common variables:
- `VITE_API_BASE_URL` (default: `/api`)
  - Frontend base used by `src/utils/api.ts`. In development, keep this as `/api` so requests are proxied by Vite.
- `VITE_API_UPLOAD_PATH` (default: `/upload_pdf/`)
- `VITE_API_LIST_PATH` (default: `/pdfs/`)
- `VITE_API_ASK_PATH` (default: `/ask/`)

Supabase (for image previews of cited pages):
- `VITE_SUPABASE_URL`
- `VITE_SUPABASE_ANON_KEY`

Example `.env` for local dev using the proxy:
```bash
VITE_API_BASE_URL=/api
VITE_API_UPLOAD_PATH=/upload_pdf/
VITE_API_LIST_PATH=/pdfs/
VITE_API_ASK_PATH=/ask/
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-key
# Optional: override proxy target without changing vite.config.ts
VITE_PROXY_TARGET=https://<your-backend-host>
```

## Dev Proxy (CORS-free local dev)

`vite.config.ts` defines a proxy from `/api` to your backend:
- Requests to `/api/**` are forwarded to `process.env.VITE_PROXY_TARGET` or the default ngrok URL in the config
- The path prefix `/api` is stripped via `rewrite`
- Adds `ngrok-skip-browser-warning` to avoid interstitial pages that break JSON parsing

To use: keep `VITE_API_BASE_URL=/api` in your `.env` and run your backend at the target URL (local tunnel/ngrok/etc.).

## Project Structure

```text
frontend/
  src/
    components/
      ChatInterface.tsx   # Chat screen with model selector, calls api.askQuestion
      ChatMessage.tsx     # Renders messages, citations, page text, lightbox for images
      DarkModeToggle.tsx  # UI toggle
      Header.tsx          # Top bar with title and dark mode toggle
      PDFList.tsx         # Documents list and "Chat" button
      PDFUpload.tsx       # Drag/drop upload with progress
    utils/
      api.ts              # API client, URL joining, Supabase client
    types/
      index.ts            # Shared TypeScript types
    App.tsx               # Orchestrates views and dark mode
    main.tsx              # App bootstrap
    index.css             # Tailwind entry
  tailwind.config.js
  vite.config.ts
  eslint.config.js
```

## Application Flow

1) App boot
- `src/main.tsx` mounts `App`
- `App.tsx` initializes dark mode from system preference or `localStorage`
- On mount, `App` calls `api.getPDFs()` to populate the list

2) Upload
- `PDFUpload` accepts PDFs; for each file it calls `api.uploadPDF()`
- Shows per-file progress/state and on success notifies `App` via `onUploadComplete`

3) List and select
- `PDFList` renders uploaded documents; clicking "Chat" sets the selected PDF in `App`

4) Chat
- `ChatInterface` captures user input and calls `api.askQuestion(question, pdf.id, model, matchCount)`
- Renders bot response using Markdown; shows citations: `pdfName`, `pageNumbers`, optional `pageTexts`
- If backend returns `matches`, the component builds page image names and fetches public URLs from Supabase Storage bucket `pdfimg` under `<pdf_id>/page_###.jpg`

## API Contract (frontend expectations)

The frontend is resilient to varying backend payload shapes but expects the following minimum behavior:

- List PDFs (`GET VITE_API_LIST_PATH`)
  - Returns array or `{ items: [...] }` or `{ data: [...] }`
  - Each item is mapped to `{ id, name, uploadDate, size? }` by `toFrontEndPdf()` using common aliases

- Upload PDF (`POST VITE_API_UPLOAD_PATH`)
  - `multipart/form-data` with `file`
  - Returns JSON describing the uploaded PDF (fields will be normalized)

- Ask question (`POST VITE_API_ASK_PATH`)
  - JSON body: `{ question, pdf_id, gemini_model?, match_count? }`
  - Returns JSON with one of:
    - `rag_answer` or `answer` (string)
    - Optional metadata: `pdfName`, `pageNumbers`, `pageTexts`
    - Optional `matches`: `[{ pdf_id, page_number, ...}]` used to compose image names

Error handling:
- Network/proxy issues are surfaced with helpful error messages (e.g., 407 proxy auth, tunneling errors)

## Styling and Dark Mode
- Tailwind CSS is configured in `tailwind.config.js`
- Dark mode is toggled by adding/removing `dark` on `document.documentElement`
- Choice is persisted to `localStorage` (`theme` = `dark` | `light`)

## Linting
```bash
npm run lint
```
Configured via `eslint.config.js` with TypeScript and React hooks rules.

## Deployment Notes
- Build with `npm run build` and serve the `dist/` directory via any static host
- Ensure production `.env` values are set at build time
- If hosting behind a reverse proxy, update `VITE_API_BASE_URL` to point directly to the backend (or keep `/api` and provide an equivalent proxy)

## Troubleshooting
- "Cannot connect to backend server":
  - Verify your tunnel/backend is running
  - Confirm `VITE_PROXY_TARGET` in your environment and that `vite.config.ts` proxy points to it
  - Keep `VITE_API_BASE_URL=/api` for dev proxying
- `407 Network Authentication Required` in list PDFs:
  - Indicates a proxy/tunnel requiring auth; authenticate or change target
- Supabase images not showing:
  - Ensure a public bucket named `pdfimg` exists
  - Uploaded page images should live at `pdfimg/<pdf_id>/page_###.jpg` and be publicly accessible

## Scripts
- `npm run dev`: start Vite dev server
- `npm run build`: build for production
- `npm run preview`: preview the production build locally
- `npm run lint`: run ESLint

## License
This project is provided as-is; integrate a license that suits your needs.


