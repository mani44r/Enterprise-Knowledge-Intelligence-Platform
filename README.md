# Company Brain

**Enterprise Knowledge Intelligence Platform** — an AI Operating System that understands company documents, GitHub repositories, meeting transcripts, and organizational memory.

Built for resume and placement portfolios as a production-quality student project running entirely locally.

---

## Features

| Module | Capabilities |
|--------|-------------|
| **Document Intelligence** | Upload PDF/DOCX/TXT/MD → chunk → embed → Qdrant → RAG queries |
| **GitHub Intelligence** | Clone repos, index code, explain architecture, analyze dependencies |
| **Meeting Intelligence** | Summarize transcripts, extract action items and decisions |
| **Organizational Memory** | Persistent store for decisions, policies, technical choices |
| **Multi-Agent System** | LangGraph supervisor routes to specialized agents |
| **Company Chat** | ChatGPT-like interface with source citations |
| **Report Generation** | Weekly, engineering, meeting, and knowledge summary reports |
| **Dashboard** | Metrics and quick actions across all modules |

---

## Architecture

```mermaid
graph TB
    subgraph Frontend["Streamlit Frontend"]
        UI[Dashboard / Chat / Documents / Repos / Meetings / Memory / Reports]
    end

    subgraph Backend["FastAPI Backend"]
        API[REST API Routes]
        SVC[Services Layer]
        AGENTS[LangGraph Multi-Agent System]
    end

    subgraph Agents["LangGraph Agents"]
        SUP[Supervisor Agent]
        RES[Research Agent]
        CODE[Code Agent]
        MEET[Meeting Agent]
        MEM[Memory Agent]
        REP[Report Agent]
    end

    subgraph AI["AI Stack"]
        GEMINI[Gemini 2.5 Pro]
        EMB[Text Embeddings]
        LC[LangChain]
    end

    subgraph Storage["Local Storage"]
        SQLITE[(SQLite - Metadata)]
        QDRANT[(Qdrant - Vectors)]
        FS[File System - Uploads]
    end

    UI -->|HTTP| API
    API --> SVC
    API --> AGENTS
    AGENTS --> SUP
    SUP --> RES & CODE & MEET & MEM & REP
    SVC --> GEMINI & EMB
    AGENTS --> GEMINI
    SVC --> QDRANT & SQLITE & FS
    RES & CODE & MEET & MEM --> QDRANT
```

### Data Flow

```
Upload → Text Extraction → Chunking → Gemini Embeddings → Qdrant
Query  → Embed Query → Vector Search → Context Retrieval → Gemini 2.5 Pro → Answer
```

### Multi-Agent Routing

```
User Query → Supervisor (intent classification)
  ├── research  → Research Agent  (documents)
  ├── code      → Code Agent       (repositories)
  ├── meeting   → Meeting Agent    (transcripts)
  ├── memory    → Memory Agent     (organizational memory)
  ├── report    → Report Agent     (report generation)
  └── general   → General Agent    (cross-source RAG)
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Streamlit |
| Backend | FastAPI |
| Database | SQLite |
| Vector DB | Qdrant (local file-based, no Docker) |
| LLM | Gemini 2.5 Pro |
| Orchestration | LangGraph + LangChain |
| Embeddings | Gemini text-embedding-004 |

---

## Project Structure

```
company_brain/
├── backend/
│   ├── agents/           # LangGraph multi-agent system
│   │   ├── state.py      # Agent state definition
│   │   ├── nodes.py      # Agent node implementations
│   │   └── graph.py      # Graph construction
│   ├── api/routes/       # FastAPI route handlers
│   ├── database/         # SQLAlchemy models & session
│   ├── models/           # Pydantic schemas
│   ├── rag/              # Chunking, embeddings, retrieval, LLM
│   ├── services/         # Business logic services
│   ├── vectorstore/      # Qdrant client wrapper
│   ├── config.py         # Application settings
│   └── main.py           # FastAPI entry point
├── frontend/
│   ├── pages/            # Streamlit page modules
│   ├── components/       # Shared UI components
│   ├── api_client.py     # HTTP client for backend
│   └── app.py            # Streamlit entry point
├── data/
│   ├── documents/        # Uploaded documents
│   ├── meetings/         # Meeting transcripts
│   └── repos/            # Cloned GitHub repos
├── database/             # SQLite DB + Qdrant data (auto-created)
├── requirements.txt
├── .env.example
└── README.md
```

---

## Setup Guide

### Prerequisites

- Python 3.11+
- Git (for GitHub repository cloning)
- [Google AI Studio API Key](https://aistudio.google.com/apikey) (free tier available)

### 1. Clone and Install

```bash
cd companies_brain
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure Environment

```bash
copy .env.example .env    # Windows
# cp .env.example .env    # macOS/Linux
```

Edit `.env` and set your Gemini API key:

```
GOOGLE_API_KEY=your_actual_api_key_here
```

Optional: set `GITHUB_TOKEN` for higher GitHub API rate limits.

### 3. Start the Backend

```bash
python -m backend.main
```

API runs at **http://127.0.0.1:8000** — docs at **http://127.0.0.1:8000/docs**

### 4. Start the Frontend

In a second terminal:

```bash
streamlit run frontend/app.py
```

Dashboard opens at **http://localhost:8501**

### Quick Start (Windows)

```bash
run_backend.bat    # Terminal 1
run_frontend.bat   # Terminal 2
```

---

## Usage Examples

### Upload a Document

1. Go to **Documents** → **Upload**
2. Upload `data/documents/sample_onboarding_guide.md`
3. Switch to **Query** and ask: *"What policies exist?"*

### Connect a GitHub Repository

1. Go to **Repositories** → **Connect**
2. Enter: `https://github.com/tiangolo/fastapi`
3. Query: *"Explain the project structure"*

### Process a Meeting

1. Go to **Meetings** → **Upload**
2. Upload `data/meetings/sample_sprint_planning.txt`
3. View auto-generated summary, action items, and decisions

### Store Organizational Memory

1. Go to **Memory** → **Add Entry**
2. Title: *"Use FastAPI instead of Flask"*
3. Category: *decision*, Team: *Engineering*
4. Later ask in Chat: *"Why was FastAPI chosen?"*

### Multi-Agent Chat

Go to **Company Chat** and try:

- *"Summarize all our documents"* → Research Agent
- *"Explain the authentication flow"* → Code Agent
- *"What tasks are pending?"* → Meeting Agent
- *"Why was FastAPI chosen?"* → Memory Agent
- *"Generate a weekly report"* → Report Agent

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/dashboard/metrics` | Platform metrics |
| POST | `/api/documents/upload` | Upload & index document |
| POST | `/api/documents/query` | Query documents |
| POST | `/api/repositories/connect` | Connect GitHub repo |
| POST | `/api/repositories/query` | Query codebase |
| POST | `/api/meetings/upload` | Upload meeting transcript |
| POST | `/api/meetings/query` | Query meetings |
| POST | `/api/memory/` | Create memory entry |
| POST | `/api/memory/query` | Query memory |
| POST | `/api/chat/` | Send chat message |
| POST | `/api/reports/generate` | Generate report |

Full interactive docs: **http://127.0.0.1:8000/docs**

---

## Database Schema

| Table | Purpose |
|-------|---------|
| `users` | User accounts |
| `documents` | Uploaded document metadata |
| `repositories` | Connected GitHub repos |
| `meetings` | Meeting transcripts & extractions |
| `memory_entries` | Organizational memory |
| `chat_sessions` | Chat session tracking |
| `chat_history` | Message history with agent attribution |
| `reports` | Generated reports |

---

## Design Decisions

- **No Docker/K8s/Cloud**: Everything runs locally with file-based Qdrant and SQLite
- **Monolithic architecture**: Single FastAPI process, not microservices
- **LangGraph supervisor pattern**: One supervisor routes to specialized agents
- **Separation of concerns**: Metadata in SQLite, vectors in Qdrant, files on disk
- **Clean architecture**: Routes → Services → RAG/Agents → Storage

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `GOOGLE_API_KEY is not set` | Add your key to `.env` |
| API Offline in sidebar | Start backend: `python -m backend.main` |
| Git clone fails | Install Git and check repo URL is public |
| Slow indexing | Large repos take time; use smaller repos for demos |
| Qdrant lock error | Stop all processes using the database folder |

---

## License

MIT — Built as a student portfolio project.
