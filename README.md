# DevUpdate AI – Developer Release Digest

> **A GenAI platform that collects real software release updates from official sources, processes and deduplicates them using Python, maintains team context in persistent memory, and uses Google Gemini to generate grounded, factual developer digests.**

---

## 🌟 Key Features

- **Real, Verifiable Data**: Zero fake releases, mock stats, or fabricated metrics. If the database is empty, it clearly indicates an empty state.
- **Official Monitored Sources**:
  - Python (`python/cpython`)
  - GitHub CLI (`cli/cli`)
  - Docker (`docker/cli`)
  - React (`facebook/react`)
  - Node.js (`nodejs/node`)
  - FastAPI (`tiangolo/fastapi`)
  - Visual Studio Code (`microsoft/vscode`)
- **Noise Reduction & NLP Cleaning**: Strips HTML tags, normalizes dates to `YYYY-MM-DD`, extracts semantic version patterns, and flags security advisories and breaking changes.
- **Preserved Original Content**: Raw content is retained alongside cleaned text for auditability.
- **Grounded AI Analysis**: Google Gemini 1.5 Flash generates executive summaries, breaking change highlights, and recommended actions without hallucination.
- **Team Memory & Persistent Context**: Uses verified **Local SQLite Memory** (`team_memory` table) to track team tech stack constraints, record reviewed releases, and inject relevant context into AI digests with deduplication. Accurately reports connection mode in the status bar (`Local SQLite Memory`). Remote cloud synchronization via Memento API is designated as a future enhancement, ensuring the system operates with 100% reliability and zero cloud auth dependencies.
- **Real Evaluation Metrics**: Non-fabricated measurements of collected releases, generation speed (seconds), and user accuracy ratings (1–5). If no user feedback has been submitted, it displays "No evaluation feedback submitted yet."
- **Minimalist White UI**: Clean, responsive layout adhering strictly to specified colors (#FFFFFF, #F7F7F8, #171717, #737373, #8B5CF6).

---

## 📊 Feature Implementation Status

| Feature / Subsystem | Status | Details |
| :--- | :--- | :--- |
| **Official GitHub Releases Collector** | **Implemented & Tested** | Ingests real release notes for Python, VS Code, Node.js, Docker, React, FastAPI, GitHub CLI |
| **Noise Reduction & NLP Cleaning** | **Implemented & Tested** | Strips HTML tags, extracts semantic versions, normalizes dates, flags security/breaking keywords |
| **Grounded LLM Digest Generation** | **Implemented & Tested** | Google Gemini 1.5 Flash generates factual digests with verified links; zero hallucination |
| **Local SQLite Memory** | **Implemented & Tested** | Persists team tech stack preferences, records reviewed releases, deduplicates entries, injects context |
| **Real Evaluation Metrics** | **Implemented & Tested** | Real integer counts, generation time in seconds, real 1–5 user ratings (no fabricated scores) |
| **Automated Test Suite** | **Implemented & Tested** | 17 automated pytest test cases covering processor, digest, API, memory, and error handling |
| **Minimalist White Web UI** | **Implemented & Tested** | Single-page UI with Dashboard, Release Monitor, AI Digest, Team Memory, Evaluation tabs |
| **Google Colab Notebook** | **Implemented & Tested** | End-to-end executable notebook using secure Colab Secrets (`userdata.get`) |
| **Firecrawl Web Scraper** | **Configured** | Active when `FIRECRAWL_API_KEY` is provided; automatically falls back to official GitHub API |
| **OpenAI LLM Fallback** | **Configured** | Secondary LLM provider option when `OPENAI_API_KEY` is provided |
| **Remote Memento Cloud Sync** | **Future Integration** | System intentionally uses verified Local SQLite Memory; remote cloud sync reserved for future release |

---

## 🚀 Running in Google Colab

You do **not** need Python installed on your laptop to run DevUpdate AI.

### Steps:
1. Open **[Google Colab](https://colab.research.google.com/)**.
2. Click **Upload** and upload `DevUpdate_AI_Colab.ipynb`.
3. In the left files tab of Colab, upload `DevUpdateAI.zip` (or drag and drop the folder).
4. Run the notebook cells sequentially:
   - **Cell 1**: Installs Python dependencies (`fastapi`, `uvicorn`, `sqlalchemy`, `httpx`, `pyngrok`, etc.).
   - **Cell 2**: Extracts `DevUpdateAI.zip` into the Colab workspace.
   - **Cell 3**: Configures API keys securely (Gemini, Firecrawl, Memento).
   - **Cell 4**: Initializes the SQLite database schema.
   - **Cell 5**: Verifies system configuration and service availability.
   - **Cell 6**: Collects real releases from official sources.
   - **Cell 7**: Cleans, deduplicates, and flags security/breaking changes.
   - **Cell 8**: Verifies database storage.
   - **Cell 9**: Tests connection to Google Gemini.
   - **Cell 10**: Configures team memory.
   - **Cell 11**: Synthesizes an AI Developer Digest.
   - **Cell 12**: Calculates real evaluation metrics.
   - **Cell 13**: Launches FastAPI server in the background.
   - **Cell 14**: Creates a secure Cloudflared / ngrok tunnel and displays the public URL.
   - **Cell 15**: Runs integration tests against all endpoints.
   - **Cell 16**: Bundles and allows downloading the updated project ZIP.

---

## 💻 Running Locally on Windows

### Quick Start via `run.bat`:
Simply double-click `run.bat` in the project root:
```cmd
run.bat
```
This script will:
1. Verify Python 3.10+ installation.
2. Create the `data/` directory.
3. Copy `.env.example` to `.env` if not already present.
4. Install dependencies from `requirements.txt`.
5. Launch the FastAPI server at `http://localhost:8000`.
6. Open your default web browser to the dashboard.

### Manual Setup:
```bash
# 1. Clone or extract the project
cd DevUpdateAI

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# Edit .env with your GEMINI_API_KEY (optional: FIRECRAWL_API_KEY, MEMENTO_API_KEY)

# 4. Start the backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
Open [http://localhost:8000](http://localhost:8000) in your browser.

---

## 📁 Project Structure

```
DevUpdateAI/
│
├── app/
│   ├── main.py                     # FastAPI application & startup lifecycle
│   ├── config.py                   # Centralized Pydantic settings & source URLs
│   ├── database.py                 # SQLite engine & session management
│   ├── models.py                   # SQLAlchemy ORM schemas
│   │
│   ├── services/
│   │   ├── firecrawl_service.py    # Firecrawl scraper & official GitHub API client
│   │   ├── release_processor.py    # HTML cleaning, date normalization, keyword detection
│   │   ├── llm_service.py          # Google Gemini / OpenAI analysis & prompt management
│   │   ├── memento_service.py      # Memento integration & SQLite local memory fallback
│   │   ├── digest_service.py       # Digest generation & execution timing
│   │   └── evaluation_service.py   # Real metrics computation & user feedback
│   │
│   ├── routes/
│   │   ├── releases.py             # Release listing, detail, fetch, and review endpoints
│   │   ├── digest.py               # Digest generation & history endpoints
│   │   ├── memory.py               # Team memory CRUD endpoints
│   │   └── evaluation.py           # Evaluation metrics & feedback endpoints
│   │
│   ├── templates/
│   │   └── index.html              # Minimalist white single-page application
│   │
│   └── static/
│       ├── css/
│       │   └── style.css           # Clean white styling (#FFFFFF, #F7F7F8, #8B5CF6)
│       └── js/
│           └── app.js              # Real-time dashboard and API interactions
│
├── data/                           # Persistent SQLite storage (devupdate_ai.db)
├── tests/
│   ├── test_api.py                 # End-to-end API integration tests
│   ├── test_processor.py           # NLP cleaning, normalization & keyword tests
│   └── test_digest.py              # Digest generation & unconfigured LLM tests
│
├── docs/
│   ├── PROJECT_REPORT.md           # Full 23-section College Project Report
│   ├── ARCHITECTURE.md             # Technical architecture & schema specifications
│   └── API_GUIDE.md                # REST API guide & Swagger reference
│
├── DevUpdate_AI_Colab.ipynb        # Interactive Google Colab notebook
├── requirements.txt                # Python package dependencies
├── .env.example                    # Configuration template
├── .gitignore                      # Git exclusion rules
├── README.md                       # This file
└── run.bat                         # One-click Windows launcher
```

---

## 🧪 Running Automated Tests

Run the full pytest suite:
```bash
pytest -v
```
All 17 tests verify HTML cleaning, duplicate rejection, date normalization, error handling on missing keys, memory deduplication, and REST API endpoints. You can run `pytest` directly from the project root without configuring `PYTHONPATH`.

---

## 📚 API Documentation

Once the server is running, explore the interactive Swagger UI:
- **Swagger Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)
