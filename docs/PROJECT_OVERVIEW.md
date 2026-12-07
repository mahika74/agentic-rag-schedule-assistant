# Project Overview — Agentic RAG Schedule Assistant

## Canonical description

The Agentic RAG Schedule Assistant is a natural-language scheduling demo built with Google Gemini, LangGraph, ChromaDB and FastAPI. It interprets schedule questions and change requests, selects retrieval or mutation tools, validates proposed changes, and stores each browser session's schedule in a relational database. It also uses the browser's IANA timezone when resolving relative dates.

The demo begins with 30 generated sample events. It is intended to demonstrate agentic tool use and retrieval—not to replace an authenticated calendar product.

## Short description

A Gemini-powered agentic scheduling assistant that retrieves, adds, updates and deletes schedule events through natural language, using LangGraph tools, ChromaDB semantic retrieval, FastAPI and browser-session database persistence.

## Medium description

Built an agentic schedule assistant that translates natural-language requests into schedule retrieval and CRUD operations. Google Gemini selects between LangGraph tools for deterministic date/time filtering, ChromaDB semantic retrieval, and event updates. FastAPI serves the web UI and REST endpoints, while SQLAlchemy persists isolated browser-session schedules in SQLite or PostgreSQL. IANA timezone context keeps relative-date interpretation aligned with the visitor's session.

## Full product description

The application provides a conversational interface for exploring and managing a sample schedule. A visitor can ask what is scheduled on a date, check a time window, find an event by meaning, or request an event to be added, moved, or removed. Gemini handles intent and tool selection through a LangGraph workflow. The tools perform deterministic filtering, semantic retrieval, validation and conflict detection. FastAPI connects the frontend to the agent and storage layer. SQLAlchemy stores the event records and initial timezone for each browser session; ChromaDB maintains a session-specific semantic index that can be rebuilt from the relational source of truth.

## Problem and approach

**Problem:** Conventional scheduling interfaces require visitors to use forms, calendars, or filters. A conversational request such as “Am I free tomorrow afternoon?” requires intent recognition, date interpretation, retrieval, and a useful response.

**Approach:** Combine an LLM reasoning layer with explicit tools. The LLM selects the action, but application code remains responsible for schedule state, date/time validation, overlap detection, and persistence.

This distinction is important: Gemini is not the database and should not invent stored events. The relational schedule is authoritative.

## Core features

1. Natural-language schedule questions and availability checks.
2. Date and time filtering for supported relative/explicit date patterns and morning/afternoon/evening/night windows.
3. Semantic search over schedule event descriptions with ChromaDB.
4. Event creation, update and deletion through an agent tool.
5. Event field, date, time and overlap validation.
6. Session-scoped schedules using an opaque HTTP-only cookie.
7. Persisted browser-session timezone and local date context.
8. SQLAlchemy storage with SQLite locally and PostgreSQL through DATABASE_URL.
9. Session-specific Chroma collections with fingerprint-based reconciliation.
10. Responsive web interface, REST API and Swagger documentation.

## Architecture and component responsibilities

| Component | Responsibility |
|---|---|
| Browser UI | Captures the request, sends browser timezone, shows chat and event list |
| FastAPI | Serves the frontend and exposes health, schedule and chat endpoints |
| Session manager | Creates/validates the opaque cookie and derives a hashed session key |
| SQLAlchemy repository | Loads and saves one browser session's schedule and timezone |
| LangGraph | Orchestrates the model/tool loop |
| Gemini | Interprets intent and selects the appropriate tool |
| get_schedule | Applies supported date/time filters or calls semantic retrieval |
| update_schedule | Performs ADD, UPDATE and DELETE with validation and conflict checks |
| ChromaDB | Provides semantic retrieval for the current session's events |

### Data flow

1. The browser determines its IANA timezone and sends it in the X-Timezone request header.
2. FastAPI sets an HTTP-only cookie for a new browser and derives a SHA-256 session key.
3. The database loads the existing schedule and its initial timezone, or seeds 30 sample events for a new session.
4. For a chat request, the app creates a Chroma collection name scoped to the session and reconciles the collection from the SQL schedule.
5. A request-scoped LangGraph agent receives the schedule, vector collection, and timezone.
6. Gemini selects get_schedule or update_schedule.
7. The tool returns a retrieval result or performs a validated mutation.
8. The resulting schedule is persisted to SQL; the Chroma index is synchronized/reconciled.

## Technical decisions

### Why agentic tool calling?

A standard chatbot could generate plausible answers without consulting the schedule. Tool calling makes retrieval and mutation explicit. The agent chooses which operation to call; deterministic code checks dates, times, fields and conflicts.

### Why use both SQL and ChromaDB?

They have different responsibilities:

- PostgreSQL/SQLite stores authoritative structured schedule records and session metadata.
- ChromaDB provides semantic retrieval over textual event representations.

Chroma is a derived index, not the system of record. Event fingerprints help avoid re-embedding unchanged entries during reconciliation.

### Why LangGraph?

LangGraph provides a stateful workflow with an agent node, tool node, and conditional routing back to the agent after a tool result.

### Why capture the timezone?

A server may run in UTC while the browser is in another timezone. The application stores the IANA timezone on first session initialization and uses it to interpret relative dates and validate event dates. The timezone does not automatically change when the visitor travels or changes device settings; a new browser session can capture a new timezone.

## Stack

- Python
- Google Gemini: gemini-3.5-flash-lite
- Gemini Embeddings: gemini-embedding-001
- LangChain
- LangGraph
- ChromaDB
- FastAPI and Pydantic
- SQLAlchemy
- SQLite / PostgreSQL
- IANA ZoneInfo / tzdata
- HTML, CSS, JavaScript
- Render
- GitHub Actions

## Verified engineering checks

The latest verified GitHub Actions runs covered:

- 23/23 deterministic schedule-tool scenarios.
- 6/6 database/session tests.
- 13/13 timezone tests.
- 4/4 Chroma reconciliation tests using a test double.
- Web/API route and frontend contract checks.
- Python compilation and JavaScript syntax.

The 23-case offline evaluation stubs the LangChain decorator and Chroma synchronization boundary. It verifies deterministic tool logic; it does not measure Gemini tool-selection accuracy or real embedding retrieval quality.

An optional eight-case live Gemini + Chroma integration harness is present in evaluation/run_live_gemini_chroma.py. It requires a valid API key and must be run separately. Its output should be reported as observed, not assumed.

## Known limitations

- The demo seeds 30 sample events; it does not import a user's real calendar.
- A browser cookie isolates a demo session but does not authenticate a person. There is no account system or cross-device sync.
- The session's timezone is fixed on initialization.
- Event times use 24-hour HH:MM values on a single local calendar date. Overnight events are not supported.
- Supported date parsing is defined in code and is not an unrestricted natural-language date parser.
- Production Gemini accuracy and live Chroma retrieval metrics have not been established by the deterministic CI suite.
- Google Calendar integration, recurring events, reminders and notification delivery are not implemented.
- The current Render Free PostgreSQL database is temporary; it is suitable for a demonstration, not durable personal data.

## Recommended project positioning

**Repository/About description**

Agentic scheduling assistant using Gemini, LangGraph, ChromaDB and FastAPI for natural-language schedule retrieval and CRUD, with timezone-aware, browser-session persistence.

**Portfolio headline**

Agentic RAG Schedule Assistant — Natural-language scheduling with validated tool execution.

**Portfolio summary**

An end-to-end agentic AI demo that converts natural-language schedule requests into retrieval and CRUD operations. Gemini chooses LangGraph tools, ChromaDB supports semantic event retrieval, and FastAPI connects the interface to SQL-backed browser sessions with timezone-aware date handling.
