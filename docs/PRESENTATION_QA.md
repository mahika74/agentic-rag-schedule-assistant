# Presentation Q&A — Agentic RAG Schedule Assistant

## 1. What problem does the project address?

It explores a conversational way to retrieve and manage schedule events. Instead of requiring the visitor to navigate multiple filters or forms, the assistant interprets a request, chooses an operation, and returns a result or validates a change.

## 2. Why is this an agentic AI project rather than a normal chatbot?

The model is connected to executable tools. It decides when to retrieve information or request an ADD, UPDATE, or DELETE operation. The application then runs deterministic logic against stored schedule data. The LLM does not directly become the source of truth.

## 3. Why use RAG?

Schedule entries contain descriptions and context that can be searched semantically. ChromaDB helps retrieve relevant events when a request is not covered by a simple date/time filter.

## 4. Why use both SQL and ChromaDB?

They have different responsibilities. SQL stores structured schedule events and session metadata. ChromaDB stores searchable text representations for semantic retrieval. The relational database is authoritative; the vector store is a derived index that can be rebuilt.

## 5. What does LangGraph do?

LangGraph builds the agent workflow. Gemini runs in the agent node, a conditional edge routes tool calls to the tool node, and the tool result returns to the agent before the final response.

## 6. How do you prevent overlapping events?

The update tool checks whether the proposed interval overlaps another event on the same date. It rejects conflicting changes before mutating the in-memory session schedule. Successful changes are then persisted.

## 7. How is a visitor's schedule separated from another visitor's?

The browser receives an opaque HTTP-only cookie. The server hashes its token to create a session key and scopes database records and the Chroma collection to that key. This separates demo browser sessions, but it is not an account or identity system.

## 8. How do you handle timezones?

The browser sends its IANA timezone. On first initialization, the database stores that timezone with the browser session. FastAPI passes it into the agent and date tools, and the agent receives the current local date/time as system context.

## 9. What happens if ChromaDB data is lost?

The SQL database remains the source of truth. On a later chat request, the application loads the session schedule and reconciles its Chroma collection using event fingerprints. Missing or changed entries are added or updated; stale entries are removed.

## 10. What is tested?

The verified CI checks include 23 deterministic schedule-tool scenarios, 6 database/session tests, 13 timezone tests, and 4 Chroma reconciliation tests, plus API/frontend contract checks and syntax validation.

The deterministic schedule suite stubs the model/tool integration boundary. The Chroma reconciliation tests use a test double. These tests do not prove production Gemini accuracy or real-world embedding Recall@K.

## 11. Have you measured live Gemini accuracy?

There is an optional eight-case live Gemini + Chroma integration harness. It exercises retrieval and ADD/UPDATE/DELETE against a temporary synthetic schedule and collection. It reports tool selection, retrieval Hit@5, mutation success, and latency. It must be run with a valid Gemini API key; do not quote metrics until the harness has actually run.

## 12. What are the current limitations?

There is no user login, no cross-device synchronization, and no real calendar integration. The demo uses sample data, has a fixed timezone per browser session, and does not support overnight events, recurring events, reminders, or notifications. The Render Free PostgreSQL database is temporary.

## 13. What would you improve next?

A sensible next phase would introduce proper user authentication and authorization, then attach schedules to authenticated user IDs rather than anonymous browser sessions. After that, recurring events, calendar integrations, reminders, and stronger live evaluation would be valuable.

## One-sentence technical summary

Gemini selects LangGraph tools; deterministic schedule logic and Chroma retrieval execute the request; FastAPI coordinates the workflow; SQL persists browser-session state; and IANA timezone context keeps relative dates aligned with the visitor's session.
