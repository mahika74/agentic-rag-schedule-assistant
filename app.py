from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from schedule_data import create_schedule
from rag import create_vectorstore

import tools
from agent import run_agent


# ============================================================
# INITIALIZE SAMPLE SCHEDULE AND VECTOR STORE
# ============================================================

tools.schedule_data = create_schedule()
tools.vectorstore = create_vectorstore(tools.schedule_data)


# ============================================================
# FASTAPI APPLICATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(
    title="Agentic RAG Schedule Assistant",
    description=(
        "Agentic RAG-based schedule assistant "
        "using Gemini, LangGraph, and ChromaDB."
    ),
    version="1.1.0"
)

# Serve the portfolio demo UI from the same origin as the API.
app.mount(
    "/static",
    StaticFiles(directory=str(FRONTEND_DIR)),
    name="static"
)


# ============================================================
# REQUEST / RESPONSE MODELS
# ============================================================

class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    response: str


# ============================================================
# WEB DEMO
# ============================================================

@app.get("/", include_in_schema=False)
def home():
    """Serve the interactive schedule assistant web interface."""
    return FileResponse(FRONTEND_DIR / "index.html")


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health")
def health():
    return {"status": "healthy"}


# ============================================================
# CHAT API
# ============================================================

@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    response = run_agent(request.message)
    return ChatResponse(response=response)


# ============================================================
# SCHEDULE API
# ============================================================

@app.get("/schedule")
def get_all_schedule():
    return {
        "count": len(tools.schedule_data),
        "events": tools.schedule_data
    }
