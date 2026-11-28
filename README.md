<div align="center">

# 🔬 PaperLens AI — Multimodal Research Paper RAG

**Upload dense academic PDFs, extract figures & tables, generate structured briefs, and ask multimodal questions powered by Google Gemini.**

![Next.js](https://img.shields.io/badge/Next.js-16-black?style=for-the-badge&logo=next.js)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Google Gemini](https://img.shields.io/badge/Google%20Gemini-2.5%20Flash-4285F4?style=for-the-badge&logo=google&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-SQLAlchemy-4479A1?style=for-the-badge&logo=mysql&logoColor=white)
![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector%20Store-FF6F00?style=for-the-badge)
![Unstructured](https://img.shields.io/badge/Unstructured-hi__res%20PDF-7C3AED?style=for-the-badge)

</div>

---

## ✨ Key Features

- **3-Pane Research Workspace**:
  - **Left Sidebar**: Drag-and-drop PDF upload with live ingestion status polling (`Parsing` → `Summarizing` → `Ready`) and library management.
  - **Center Viewer**: Native **PDF Reader**, **Figures & Tables Gallery** (with AI-generated captions and one-click *"Ask AI about this"*), and a structured **Paper Brief**.
  - **Right AI Analyst**: Grounded Q&A chat with Markdown/table rendering, quick-prompt chips, and expandable **Sources Used** page citations.
- **True Multimodal RAG**: Uses a *Summary-for-Retrieval, Raw-for-Generation* pattern—table/figure summaries are indexed in ChromaDB for search, while original HTML tables and PNG figures are passed directly to Gemini Vision when answering questions.
- **Modular & Agent-Ready**: Business logic lives in clean, single-purpose services (`pdf_parser.py`, `multimodal_llm.py`, `vector_store.py`) so you can easily wrap them as **MCP tools** or **LangGraph agents** later.

---

## 🏗️ System Design & Architecture

```mermaid
flowchart TB
    subgraph Frontend["Frontend Dashboard (Next.js + Tailwind CSS)"]
        Sidebar["PaperSidebar<br/>Upload & Status Polling"]
        Viewer["PaperViewer<br/>PDF · Figures & Tables · Brief"]
        Chat["ChatPanel<br/>Multimodal Q&A + Citations"]
    end

    subgraph Backend["FastAPI Backend (Python)"]
        API["REST Routers<br/>/api/papers · /api/chat"]
        BG["BackgroundTasks<br/>Async Ingestion Worker"]
        Services["Modular Services<br/>pdf_parser · multimodal_llm · vector_store"]
    end

    subgraph Storage["Local Persistence Layer"]
        MySQL[("MySQL<br/>papers · paper_assets · chat_messages")]
        Chroma[("ChromaDB<br/>Vector Embeddings")]
        Disk["Local Disk<br/>PDFs & Extracted PNGs"]
    end

    LLM["Google Gemini API<br/>gemini-2.5-flash & text-embedding-004"]

    Sidebar -->|Upload PDF| API
    Viewer -->|Load PDF / Assets| API
    Chat -->|Ask Question| API

    API -->|Queue Job| BG
    API -->|Query & Save Chat| MySQL
    API -->|RAG Retrieval| Services

    BG --> Services
    Services -->|Partition & Crop| Disk
    Services -->|Summarize & Vision Q&A| LLM
    Services -->|Index & Search| Chroma
    Services -->|Save Assets & Brief| MySQL
```

---

## 🔄 Workflows

### 1. Multimodal Ingestion Pipeline (Upload → Ready)

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as Next.js Dashboard
    participant API as FastAPI (/upload)
    participant BG as Ingestion Pipeline
    participant Unst as Unstructured (hi_res)
    participant Gem as Google Gemini
    participant DB as MySQL & ChromaDB

    User->>UI: Drops Research Paper PDF
    UI->>API: POST /api/papers/upload
    API->>DB: Save Paper (status="processing")
    API-->>UI: Return paper_id immediately
    API->>BG: Trigger BackgroundTask

    BG->>Unst: partition_pdf(hi_res) + chunk_by_title
    Unst-->>BG: Text chunks, HTML tables, Base64 figures
    BG->>Gem: Summarize tables & describe figure PNGs
    Gem-->>BG: Searchable summaries
    BG->>DB: Save PaperAssets (MySQL) & Embeddings (ChromaDB)
    BG->>Gem: Generate structured Paper Brief
    BG->>DB: Save Brief & set status="ready"

    UI->>API: Poll GET /api/papers/{id}
    API-->>UI: Unlock Viewer, Gallery & AI Analyst
```

### 2. Multimodal Q&A & Retrieval Pipeline

```mermaid
flowchart LR
    Q["User Question<br/>(Optional: Focused Figure)"] --> Embed["Embed Query<br/>(text-embedding-004)"]
    Embed --> Search["ChromaDB Similarity Search<br/>Filter by paper_id (Top-K)"]
    Search --> Hydrate["Hydrate Raw Context<br/>Text + HTML Tables + PNG Images"]
    Hydrate --> Prompt["Multimodal HumanMessage<br/>(System Prompt + Context + Images + History)"]
    Prompt --> Gemini["Gemini 2.5 Flash"]
    Gemini --> Save["Save Answer & Sources<br/>to MySQL (chat_messages)"]
    Save --> Render["Render Markdown Answer<br/>+ Expandable Page Citations"]
```

---

## 🧰 Tech Stack

| Layer | Technology | Role |
| :--- | :--- | :--- |
| **Frontend** | Next.js 16 (App Router), TypeScript, Tailwind CSS, `lucide-react`, `react-markdown` | 3-pane interactive research dashboard |
| **Backend** | FastAPI, Uvicorn, Pydantic | REST API & `BackgroundTasks` async ingestion |
| **Relational DB** | MySQL + SQLAlchemy (`pymysql`) | Stores `papers`, `paper_assets`, and `chat_messages` |
| **Vector DB** | ChromaDB (`langchain-chroma`) | Persistent local vector store for semantic retrieval |
| **PDF Parsing** | Unstructured (`unstructured[pdf]`), Poppler, Tesseract, `libmagic` | Multi-column layout parsing, OCR, HTML tables, and figure cropping |
| **AI & Embeddings** | Google Gemini (`langchain-google-genai`) | Multimodal summarization, Vision Q&A, and embeddings |

---

## 📁 Project Structure

```text
multi_modal_rs_rag/
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI app, CORS, static mounts
│   │   ├── config.py                  # .env settings & local storage paths
│   │   ├── database/
│   │   │   ├── connection.py          # MySQL SQLAlchemy engine & session
│   │   │   └── models.py              # Paper, PaperAsset, ChatMessage tables
│   │   ├── routers/
│   │   │   ├── papers.py              # Upload, list, detail, delete endpoints
│   │   │   └── chat.py                # Chat history & multimodal Q&A endpoints
│   │   ├── schemas/
│   │   │   └── paper.py               # Pydantic request/response schemas
│   │   └── services/
│   │       ├── pdf_parser.py          # Unstructured hi_res + chunk_by_title
│   │       ├── multimodal_llm.py      # Gemini summarization & Vision Q&A
│   │       ├── vector_store.py        # ChromaDB add/query/delete helpers
│   │       ├── ingestion_pipeline.py  # End-to-end background ingestion
│   │       └── rag_pipeline.py        # Retrieval + raw asset hydration + answer
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── app/page.tsx               # 3-pane dashboard orchestrator
│       ├── components/
│       │   ├── PaperSidebar.tsx       # Upload dropzone & paper library
│       │   ├── PaperViewer.tsx        # PDF, Figures & Tables, Paper Brief tabs
│       │   └── ChatPanel.tsx          # AI Analyst chat & citation drawer
│       └── lib/api.ts                 # Typed FastAPI client
└── README.md
```

---

## 🚀 Local Setup Guide

### 1. System Prerequisites (macOS)
* **MySQL** running locally on port `3306`
* **Poppler, Tesseract, and libmagic** (required by Unstructured):
  ```bash
  brew install poppler tesseract libmagic
  ```

### 2. Create the MySQL Database
```sql
CREATE DATABASE IF NOT EXISTS research_rag;
```

### 3. Configure & Start the Backend
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env with your GEMINI_API_KEY and MYSQL_URL

uvicorn app.main:app --reload --port 8000
```
> Swagger API docs are available at `http://localhost:8000/docs`.

### 4. Start the Frontend
```bash
cd frontend
npm install
npm run dev
```
Open **[http://localhost:3000](http://localhost:3000)** and upload a research paper PDF!
