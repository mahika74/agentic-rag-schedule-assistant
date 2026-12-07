import hashlib
import os
from pathlib import Path

from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings


# ------------------------------------------------------------
# Gemini Embeddings
# ------------------------------------------------------------

embeddings = GoogleGenerativeAIEmbeddings(
    model="gemini-embedding-001"
)


# ------------------------------------------------------------
# Event → RAG Document
# ------------------------------------------------------------

def event_to_document(event):
    return (
        f"Event ID: {event['id']}. "
        f"Title: {event['title']}. "
        f"Type: {event['event_type']}. "
        f"Date: {event['date']}. "
        f"Time: {event['start_time']} to {event['end_time']}. "
        f"Description: {event['description']}. "
        f"Location: {event['location']}. "
        f"Status: {event['status']}."
    )


def event_fingerprint(event) -> str:
    return hashlib.sha256(
        event_to_document(event).encode("utf-8")
    ).hexdigest()


def event_metadata(event) -> dict:
    return {
        "event_id": event["id"],
        "title": event["title"],
        "event_type": event["event_type"],
        "date": event["date"],
        "start_time": event["start_time"],
        "end_time": event["end_time"],
        "location": event["location"],
        "status": event["status"],
        "fingerprint": event_fingerprint(event),
    }


# ------------------------------------------------------------
# Create / reconcile session-scoped ChromaDB
# ------------------------------------------------------------

def create_vectorstore(schedule_data, collection_name="schedule_assistant"):
    # Keep the local index across requests within the same runtime. On Render,
    # this directory is ephemeral, so a service restart clears it and the SQL
    # schedule is used to rebuild the index on the next chat request.
    persist_directory = Path(
        os.getenv("CHROMA_PERSIST_DIRECTORY", "data/chroma")
    ).expanduser().resolve()
    persist_directory.mkdir(parents=True, exist_ok=True)

    vectorstore = Chroma(
        collection_name=collection_name,
        embedding_function=embeddings,
        persist_directory=str(persist_directory),
    )

    # The relational database is the source of truth. Reconcile Chroma on
    # every request so a worker restart or a request routed to another worker
    # cannot leave a stale retrieval index behind. Only changed/new events are
    # re-embedded; unchanged events do not incur another embedding request.
    existing = vectorstore._collection.get(include=["metadatas"])
    existing_ids = existing.get("ids", [])
    existing_metadatas = existing.get("metadatas") or []
    existing_fingerprints = {
        event_id: (metadata or {}).get("fingerprint")
        for event_id, metadata in zip(existing_ids, existing_metadatas)
    }

    desired_by_id = {
        event["id"]: event
        for event in schedule_data
    }

    stale_ids = [
        event_id
        for event_id in existing_ids
        if event_id not in desired_by_id
    ]
    if stale_ids:
        vectorstore.delete(ids=stale_ids)

    changed_events = [
        event
        for event_id, event in desired_by_id.items()
        if existing_fingerprints.get(event_id) != event_fingerprint(event)
    ]

    if changed_events:
        vectorstore.add_texts(
            texts=[event_to_document(event) for event in changed_events],
            metadatas=[event_metadata(event) for event in changed_events],
            ids=[event["id"] for event in changed_events],
        )

    return vectorstore


# ------------------------------------------------------------
# Sync one event
# ------------------------------------------------------------

def sync_event_to_chroma(vectorstore, event):
    # Chroma's upsert path replaces the document/metadata for the stable ID.
    # No delete-then-add gap is needed.
    vectorstore.add_texts(
        texts=[event_to_document(event)],
        metadatas=[event_metadata(event)],
        ids=[event["id"]],
    )
