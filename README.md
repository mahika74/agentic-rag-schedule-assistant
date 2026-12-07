# Agentic RAG Schedule Assistant

> A natural-language scheduling assistant that combines Gemini tool calling, LangGraph orchestration, ChromaDB retrieval, timezone-aware date handling, and database-backed browser sessions.

[**Live demo**](https://agentic-rag-schedule-assistant-r2cm.onrender.com/) · [**API docs**](https://agentic-rag-schedule-assistant-r2cm.onrender.com/docs) · [**Health check**](https://agentic-rag-schedule-assistant-r2cm.onrender.com/health) · [**Project overview**](docs/PROJECT_OVERVIEW.md) · [**Demo script**](docs/DEMO_SCRIPT.md) · [**Presentation Q&A**](docs/PRESENTATION_QA.md) · [**Screenshot guide**](docs/SCREENSHOT_GUIDE.md)

---

## What it does

The assistant lets a visitor ask about a schedule or modify it using ordinary language. Gemini determines which operation is needed and uses a LangGraph workflow to call one of two tools:

- **get_schedule** — retrieves events using date/time filters or semantic search.
- **update_schedule** — adds, updates, or deletes events, with input validation and overlap checks.

The project is a demonstrator of agentic retrieval and tool execution. It starts each browser session with 30 generated sample events; it is not a connected personal calendar.

## Product capabilities

- Natural-language schedule questions and availability checks.
- Date-aware retrieval for today, tomorrow, day after tomorrow, weekdays, ISO dates, month/day phrases, and “in N days”.
- Time-window filters for morning, afternoon, evening, and night.
- Semantic retrieval of schedule entries through ChromaDB.
- Add, update, and delete operations through an agent tool.
- Validation of event dates, times, required fields, field lengths, and overlapping events.
- Browser-session isolation using an opaque HTTP-only cookie.
- Persisted schedule events and the initial IANA timezone using SQLAlchemy.
- SQLite for local development and PostgreSQL through DATABASE_URL for deployment.
- Session-specific Chroma collections with fingerprint-based reconciliation.
- A responsive browser interface and a separate FastAPI/Swagger API.

## Live demo

- Web application: https://agentic-rag-schedule-assistant-r2cm.onrender.com/
- Swagger/OpenAPI: https://agentic-rag-schedule-assistant-r2cm.onrender.com/docs
- Backend health: https://agentic-rag-schedule-assistant-r2cm.onrender.com/health

The health endpoint reports the active database driver. The deployed instance was checked after PostgreSQL configuration and returned a healthy status with PostgreSQL storage.

**Demo-data warning:** the application uses browser-session separation, not user accounts. There is no sign-in, authorization model, or cross-device synchronization. Do not enter personal or sensitive schedule information. The Render Free PostgreSQL database is temporary and its data must not be treated as long-term storage.

## Example requests

| Goal | Example prompt |
|---|---|
| Retrieve today's events | “What do I have scheduled today?” |
| Check availability | “Am I free tomorrow afternoon?” |
| Find a semantic match | “When is my next workshop?” |
| Add an event | “Add a project review the day after tomorrow at 10 AM.” |
| Update an event | “Move my project review to 11:30 AM.” |
| Delete an event | “Delete my project review.” |

The natural-language model interprets the request and selects a tool. Date filters and event validation are deterministic application logic; the LLM is not the source of truth for stored events.

## Architecture

~~~mermaid
flowchart TB
    U[Visitor] --> WEB[Responsive Web UI]
    WEB --> API[FastAPI]
    WEB -->|Browser IANA timezone| API
    API --> COOKIE[HTTP-only session cookie]
    API --> DB[(SQLAlchemy repository<br/>SQLite locally / PostgreSQL in deployment)]
    API --> AGENT[Request-scoped LangGraph agent]
    AGENT <--> GEMINI[Google Gemini]
    AGENT --> GET[get_schedule]
    AGENT --> UPDATE[update_schedule]
    GET --> FILTER[Date and time filters]
    GET --> CHROMA[(Session-specific Chroma collection)]
    UPDATE --> VALIDATE[Validation and conflict checks]
    VALIDATE --> DB
    VALIDATE --> CHROMA
    DB -->|Source of truth| API
    CHROMA -->|Reconciled retrieval index| GET
    API --> WEB
~~~

### Request flow

1. The browser sends its IANA timezone to FastAPI and receives an opaque HTTP-only session cookie.
2. FastAPI hashes the cookie token and uses that key to load the visitor's isolated schedule and stored timezone.
3. For chat requests, the application creates a request-scoped LangGraph agent whose tools receive only that session's schedule and vector collection.
4. Gemini chooses whether to retrieve schedule information or perform a mutation.
5. The tools apply date/time logic, validation, and overlap checks. Successful changes are saved to the relational database.
6. The Chroma collection is synchronized with the schedule and is treated as a rebuildable retrieval index; the SQL database remains the source of truth.

### Storage design

- **Relational database:** stores the browser-session record, its timezone, and schedule events. SQLite is the local default; PostgreSQL is selected through DATABASE_URL.
- **Vector index:** stores text representations and fingerprints of that session's events. CHROMA_PERSIST_DIRECTORY defaults to data/chroma.
- **Recovery:** if the Chroma directory is lost, the next chat request reconciles the vector collection from the relational schedule. On an ephemeral Render filesystem, the Chroma cache can be rebuilt after a restart; PostgreSQL must be configured for schedule durability.

## API

| Method | Route | Purpose |
|---|---|---|
| GET | / | Serves the interactive web application |
| GET | /health | Checks database connectivity and reports the storage backend |
| GET | /schedule | Returns the current browser session's events, timezone, and local date |
| POST | /chat | Sends a natural-language request to the agent |
| GET | /docs | Opens the interactive Swagger documentation |

Example chat request:

~~~json
{
  "message": "What do I have scheduled tomorrow?"
}
~~~

The response contains the assistant's natural-language answer.

## Technology stack

| Technology | Role |
|---|---|
| Python | Application and scheduling logic |
| Google Gemini (gemini-3.5-flash-lite) | Natural-language reasoning and tool selection |
| LangChain | Model and tool integration |
| LangGraph | Agent workflow and tool-routing loop |
| ChromaDB | Per-session semantic retrieval index |
| Gemini Embeddings (gemini-embedding-001) | Event and query embeddings |
| FastAPI and Pydantic | Web application, REST API, and request validation |
| SQLAlchemy | Relational persistence |
| SQLite / PostgreSQL | Local and deployed schedule storage |
| IANA ZoneInfo / tzdata | Timezone-aware date resolution |
| HTML, CSS, JavaScript | Responsive browser interface |
| Render | Deployment |

## Run locally

### 1. Clone and create a virtual environment

~~~powershell
git clone https://github.com/mahika74/agentic-rag-schedule-assistant.git
cd agentic-rag-schedule-assistant

python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
~~~

### 2. Configure environment variables

Copy the example file:

~~~powershell
Copy-Item .env.example .env
~~~

Set your Gemini key in the repository-root .env file. Keep the local SQLite and Chroma defaults unless you intentionally want to use another database or index location.

~~~text
GOOGLE_API_KEY=your_gemini_api_key
DATABASE_URL=sqlite:///./data/schedules.db
CHROMA_PERSIST_DIRECTORY=data/chroma
~~~

Never commit .env or share API keys.

### 3. Start the application

~~~powershell
uvicorn app:app --reload --host 127.0.0.1 --port 8000
~~~

Open http://127.0.0.1:8000 for the web application or http://127.0.0.1:8000/docs for Swagger.

## Evaluation and testing

The repository includes deterministic tests and a separate live integration harness.

| Check | Scope | Latest verified result |
|---|---|---:|
| Offline schedule-tool evaluation | Date/time retrieval, ADD/UPDATE/DELETE logic, validation and conflict handling; LangChain/Chroma boundary stubbed | 23/23 passed |
| Database tests | Browser-session isolation, persistence, empty schedules, URL normalization, schema migration | 6/6 passed |
| Timezone tests | Local date boundaries, relative dates, weekday interpretation, date validation and sample seeding | 13/13 passed |
| Chroma reconciliation tests | Persistent directory configuration, unchanged-event reuse, changed/stale events and collection isolation using a test double | 4/4 passed |
| Web/API contract checks | Routes, cookie configuration, session timezone, database and frontend assets | Passed |
| JavaScript syntax | Frontend script parse check | Passed |

Run the checks from the repository root:

~~~powershell
python evaluation/run_offline_evaluation.py
python -m unittest evaluation.test_database -v
python -m unittest evaluation.test_timezone -v
python -m unittest evaluation.test_rag_store -v
python evaluation/check_web_demo.py
node --check frontend/app.js
~~~

### Optional live Gemini + Chroma integration test

The repository also contains an eight-case live evaluation harness at evaluation/run_live_gemini_chroma.py. It uses the actual Gemini model, embeddings, LangGraph agent, ChromaDB and tools with a temporary synthetic schedule and temporary collection. It measures tool selection, retrieval Hit@5, mutation success and local end-to-end latency.

Run it only when a Gemini API key is configured:

~~~powershell
python evaluation/run_live_gemini_chroma.py
~~~

This is an integration smoke test, not a statistically conclusive benchmark. The GitHub Actions checks above do not call Gemini or establish production model accuracy, deployed latency, or general RAG quality. Run the live harness and report its actual output before making claims about those metrics.

## Scope and limitations

- This is a sample-data demo, not a personal calendar product.
- Browser-session isolation is not account authentication. There is no login, role management, or cross-device schedule synchronization.
- The timezone is captured when a browser session is initialized and remains fixed for that session.
- Events use a date plus 24-hour local start/end times. Overnight events are not supported.
- The schedule tools support a defined set of relative and explicit date patterns; this is not unrestricted natural-language date understanding.
- The live Gemini/Chroma harness must be run separately to measure actual model and embedding behavior.
- Google Calendar synchronization, reminders, recurring events, and notification delivery are not implemented.

## Repository layout

~~~text
.
├── frontend/
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── evaluation/
│   ├── run_offline_evaluation.py
│   ├── run_live_gemini_chroma.py
│   ├── test_database.py
│   ├── test_timezone.py
│   ├── test_rag_store.py
│   └── check_web_demo.py
├── docs/
│   ├── PROJECT_OVERVIEW.md
│   ├── DEMO_SCRIPT.md
│   ├── PRESENTATION_QA.md
│   └── SCREENSHOT_GUIDE.md
├── agent.py
├── app.py
├── database.py
├── rag.py
├── schedule_data.py
├── time_utils.py
├── tools.py
├── requirements.txt
└── .env.example
~~~

---

## Project positioning

**Recommended GitHub About description:**

Agentic scheduling assistant using Gemini, LangGraph, ChromaDB and FastAPI for natural-language schedule retrieval and CRUD, with timezone-aware, browser-session persistence.

**Recommended portfolio tagline:**

Turn natural-language scheduling requests into validated actions with an agentic RAG workflow.
