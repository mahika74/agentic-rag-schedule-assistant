
from fastapi import FastAPI
from pydantic import BaseModel

from schedule_data import create_schedule

from rag import create_vectorstore

import tools
from agent import run_agent


# ============================================================
# INITIALIZE SCHEDULE
# ============================================================

tools.schedule_data = create_schedule()

tools.vectorstore = create_vectorstore(
    tools.schedule_data
)


# ============================================================
# FASTAPI
# ============================================================

app = FastAPI(
    title="Agentic RAG Schedule Assistant",
    description=(
        "Agentic RAG-based schedule assistant "
        "using Gemini, LangGraph, and ChromaDB."
    ),
    version="1.0.0"
)


# ============================================================
# REQUEST / RESPONSE MODELS
# ============================================================

class ChatRequest(BaseModel):

    message: str


class ChatResponse(BaseModel):

    response: str


# ============================================================
# ROOT
# ============================================================

@app.get("/")
def root():

    return {
        "message": (
            "Agentic RAG Schedule "
            "Assistant is running"
        ),
        "status": "healthy"
    }


# ============================================================
# HEALTH
# ============================================================

@app.get("/health")
def health():

    return {
        "status": "healthy"
    }


# ============================================================
# CHAT
# ============================================================

@app.post(
    "/chat",
    response_model=ChatResponse
)
def chat(
    request: ChatRequest
):

    response = run_agent(
        request.message
    )

    return ChatResponse(
        response=response
    )


# ============================================================
# SCHEDULE
# ============================================================

@app.get("/schedule")
def get_all_schedule():

    return {
        "count": len(
            tools.schedule_data
        ),
        "events": tools.schedule_data
    }
