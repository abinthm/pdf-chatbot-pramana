# Welcome to Pramana PDF Chatbot! 🚀




## 1. The "Why" Behind Everything (The Tech Rizz Explained)

Standard RAG (Retrieval-Augmented Generation) templates on YouTube are honestly *mid*. They just slice a PDF into random chunks, run a basic vector search, and dump whatever matches into an LLM. It's cheap, it hallucinates, and it has no compliance. 

Here is the **why** behind our premium features:

### 🧠 Why we use Sliding-Window Context Expansion (Algorithmic RAG)
* **The Problem:** If we make vector chunks too large, vector matching precision becomes sloppy. If we make chunks too small, the LLM loses the surrounding narrative context and gets confused.
* **Our Solution:** We store highly focused, smaller chunks (like sentences) to maximize vector matching precision. But when a chunk matches, our custom **Sliding-Window Expander** in the backend retrieves and merges its neighboring chronological parent chunks (e.g. `chunk_idx - 1` and `chunk_idx + 1`). This feeds Gemini a clean, complete story with elite narrative context.

### ⚡ Why we use a Cross-Encoder Neural Reranker
* **The Problem:** Vector database similarity search (`pgvector` cosine similarity) only matches keywords and semantic shapes—it doesn't actually understand if the retrieved chunk answers your specific question.
* **Our Solution:** We run a two-stage search! First, vector search grabs 20 candidates (high recall). Then, our **Transformer Cross-Encoder** evaluates the actual relationship between the question and each candidate block, scoring them on true relevance (high precision). We filter down to the best 3 chunks. This is how we achieve state-of-the-art SaaS search quality on a local CPU.

### 🎨 Why we built the Split-Screen Interactive Document Canvas
* **The Problem:** Clicking a source citation and just opening a static OCR screenshot in a new browser window is a major boomer UI design. It ruins the flow of the conversation.
* **Our Solution:** We split the viewport into a left-side chat feed and a right-side document canvas. The right-side canvas renders high-DPI page images from your storage bucket. When you click an inline citation or a collapsible text box, the right-side canvas **smoothly scrolls to that exact page** and draws a glowing blue border with a pulsing micro-animation. It feels premium and responsive.


---

## 2. The Clean Architecture Masterclass (For Students)

If you take one thing away from this codebase, let it be **Clean Architecture**. Do not dump all your database queries, business rules, and API endpoints into one massive `main.py` file. That is how spaghetti is made.

Here is how our codebase is layered, designed to be simple enough to understand but powerful enough for enterprise systems:

```mermaid
graph TD
    subgraph UI Layer [Vite + React Frontend]
        View[Split-Screen Views] -->|API Calls| Util[utils/api.ts]
    end

    subgraph API Controller Layer
        Router[FastAPI Routers] -->|Dependencies| Service[Business Services]
    end

    subgraph Core Domain Layer
        Service -->|Validates| Enums[Domain Enums & Entities]
    end

    subgraph Infrastructure Adapters
        Service -->|Queries| Repo[SQLAlchemy Repositories]
        Service -->|Calls| Storage[GCS / Azure / Local Storage]
        Service -->|Invokes| LLM[Gemini / Cross-Encoder Models]
    end
```

### The Architectural Layers
1. **Domain Layer (`app/domain`)**: This is the heart of the app. It defines our core business data models (`entities.py`) and strict type definitions (`enums.py`). It does not know *anything* about databases, FastAPI, or storage buckets. It is pure python logic.
2. **Service Layer (`app/services`)**: This is where the magic happens. `DocumentProcessor` handles document rendering, chunking, and embedding. `ChatService` handles search, reranking, and Gemini streaming.
3. **Repository Layer (`app/infrastructure/repositories`)**: This is where the database queries live. If we want to change PostgreSQL to MySQL or MongoDB, we only change the repository files—the Service Layer remains completely untouched!
4. **Adapter Layer (`app/infrastructure/storage` etc.)**: These are wrappers for external tools (Supabase, Azure, GCP, Google Vision, SentenceTransformers). They act as plug-and-play components.

### 💡 Why is Clean Architecture important for your sanity?
Imagine buying a premium computer. If the monitor breaks, you just unplug it and buy a new one because they are separate modular components. But on a cheap all-in-one computer, if the monitor screen cracks, you have to throw the whole computer away.

**Clean Architecture makes your code modular.** If you want to swap the PDF image renderer from PyMuPDF to PDF2Image, or change your AI model from Gemini to Azure OpenAI, you only change **one** adapter file. Nothing else breaks! It makes refactoring incredibly safe and keeps the code incredibly readable for the next generation of interns (you guys!).

---

## 3. How to Run This Locally (The Zero-Stress Setup)

I have configured the app so that it runs **100% locally**! You only need to supply your Gemini API key.

### Step 1: Clone and Start Databases
Open Docker Desktop and start PostgreSQL (with vector support) and Redis:
```powershell
cd backend
docker compose up -d
```

### Step 2: Configure Backend Environment
Open [backend/.env](file:///d:/DEV/pdf-chatbot-pramana/backend/.env) and insert your Gemini key:
```env
GEMINI_API_KEY=your_actual_gemini_key_here
VISION_CREDENTIALS_PATH=json path
```
*(Notice that `STORAGE_BACKEND=local` is already set, so you don't need Supabase!)*

### Step 3: Boot Up the Backend
Open a terminal in the `backend` directory, activate the environment, install packages, apply migrations, and run:
```powershell

# Create environment
python -m venv .venv

# Activate
.venv\Scripts\Activate.ps1

# Install
pip install -r requirements.txt

# Run database migrations
alembic upgrade head

# Start API server (Terminal A)
uvicorn main:app --reload --port 8000

# Start Background Worker (Terminal B)
python -m app.worker
```

### Step 4: Boot Up the Frontend
Open a third terminal, navigate to the `frontend` folder, and launch:
```powershell
cd frontend
npm run dev
```
Open **`http://localhost:5173`** in your browser, upload your favorite PDF, and watch the magic happen!

---

## 4. The Juniors' Code of Conduct (Read This or Else ⚠️)

As my juniors inheriting this repository, I expect you to maintain its high engineering standards:
* **Rule #1: Respect the Separation of Concerns.** Do not write SQL queries inside your router endpoints, and do not put API controllers inside the domain entities. Keep them in their respective layers!
* **Rule #2: Write Clean Enums.** Use the type-safe Domain Enums (`enums.py`) whenever dealing with statuses or block types. Do not use raw, hardcoded string literals!
* **Rule #3: Dynamic Lazy Imports.** If you add a new third-party cloud SDK, make sure to import it *locally* inside its initializer so that developers who run the app locally offline don't get boot-time `ModuleNotFoundError` crashes!



