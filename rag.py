
import os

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


# ------------------------------------------------------------
# Create ChromaDB
# ------------------------------------------------------------

def create_vectorstore(schedule_data, collection_name="schedule_assistant"):

    documents = [
        event_to_document(event)
        for event in schedule_data
    ]

    ids = [
        event["id"]
        for event in schedule_data
    ]

    metadata = [
        {
            "event_id": event["id"],
            "title": event["title"],
            "event_type": event["event_type"],
            "date": event["date"],
            "start_time": event["start_time"],
            "end_time": event["end_time"],
            "location": event["location"],
            "status": event["status"]
        }
        for event in schedule_data
    ]

    vectorstore = Chroma(
        collection_name=collection_name,
        embedding_function=embeddings
    )

    # Prevent duplicate insertion if the collection already exists.
    existing_count = vectorstore._collection.count()

    if existing_count == 0 and documents:

        vectorstore.add_texts(
            texts=documents,
            metadatas=metadata,
            ids=ids
        )

    return vectorstore


# ------------------------------------------------------------
# Sync one event
# ------------------------------------------------------------

def sync_event_to_chroma(vectorstore, event):

    event_id = event["id"]

    try:
        vectorstore.delete(
            ids=[event_id]
        )
    except Exception:
        pass

    document = event_to_document(event)

    metadata = {
        "event_id": event["id"],
        "title": event["title"],
        "event_type": event["event_type"],
        "date": event["date"],
        "start_time": event["start_time"],
        "end_time": event["end_time"],
        "location": event["location"],
        "status": event["status"]
    }

    vectorstore.add_texts(
        texts=[document],
        metadatas=[metadata],
        ids=[event_id]
    )
