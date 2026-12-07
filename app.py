from __future__ import annotations

import hashlib
import secrets
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from agent import run_agent
from database import ScheduleRepository
from rag import create_vectorstore
from schedule_data import create_schedule
from tools import schedule_data as legacy_schedule_data, vectorstore as legacy_vectorstore


BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR / "frontend"
SESSION_COOKIE = "schedule_session"
SESSION_MAX_AGE = 60 * 60 * 24 * 180

repository = ScheduleRepository()


app = FastAPI(
    title="Agentic RAG Schedule Assistant",
    description=(
        "Session-isolated schedule assistant using Gemini, LangGraph, "
        "ChromaDB, and persistent database storage."
    ),
    version="1.2.0",
)

app.mount(
    "/static",
    StaticFiles(directory=str(FRONTEND_DIR)),
    name="static",
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


class ChatResponse(BaseModel):
    response: str


def get_session_identity(request: Request, response: Response) -> tuple[str, str]:
    """Return an opaque per-browser cookie and a non-reversible DB key."""
    token = request.cookies.get(SESSION_COOKIE, "")
    if not (32 <= len(token) <= 80) or not all(
        char.isalnum() or char in "-_" for char in token
    ):
        token = secrets.token_urlsafe(32)
        forwarded_proto = request.headers.get("x-forwarded-proto", "")
        is_https = request.url.scheme == "https" or forwarded_proto.split(",")[0].strip() == "https"
        response.set_cookie(
            key=SESSION_COOKIE,
            value=token,
            max_age=SESSION_MAX_AGE,
            httponly=True,
            secure=is_https,
            samesite="lax",
            path="/",
        )

    session_key = hashlib.sha256(token.encode("utf-8")).hexdigest()
    return token, session_key


def load_session_schedule(request: Request, response: Response) -> tuple[str, list[dict]]:
    _token, session_key = get_session_identity(request, response)
    schedule = repository.load_or_create_schedule(session_key, create_schedule)
    return session_key, schedule


def session_vectorstore(session_key: str, schedule: list[dict]):
    """Give each browser session its own Chroma collection."""
    suffix = hashlib.sha256(session_key.encode("utf-8")).hexdigest()[:24]
    return create_vectorstore(schedule, collection_name=f"schedule_{suffix}")


@app.get("/", include_in_schema=False)
def home(request: Request, response: Response):
    get_session_identity(request, response)
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/health")
def health():
    repository.health_check()
    return {
        "status": "healthy",
        "storage": repository.backend,
    }


@app.get("/schedule")
def get_all_schedule(request: Request, response: Response):
    session_key, schedule = load_session_schedule(request, response)
    return {
        "count": len(schedule),
        "events": schedule,
        "scope": "browser-session",
        "storage": repository.backend,
    }


@app.post("/chat", response_model=ChatResponse)
def chat(request: Request, response: Response, payload: ChatRequest):
    session_key, schedule = load_session_schedule(request, response)
    vectorstore = session_vectorstore(session_key, schedule)

    # The agent's tools are constructed around this visitor's schedule and
    # Chroma collection; no mutable module-level user data is shared.
    assistant_response = run_agent(
        payload.message,
        schedule_data=schedule,
        vectorstore=vectorstore,
    )

    repository.save_schedule(session_key, schedule)
    return ChatResponse(response=assistant_response)
