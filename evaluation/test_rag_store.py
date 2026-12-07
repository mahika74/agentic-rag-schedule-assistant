#!/usr/bin/env python3
"""Unit tests for persistent, fingerprint-based Chroma reconciliation."""
from __future__ import annotations

import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch


# Test the actual repository rag.py logic without making Gemini embedding calls
# or requiring the ChromaDB runtime package in the unit-test environment.
FAKE_COLLECTIONS: dict[tuple[str, str], dict[str, dict]] = {}


class FakeEmbeddings:
    def __init__(self, *args, **kwargs):
        pass


class FakeCollection:
    def __init__(self, state: dict[str, dict]):
        self.state = state

    def get(self, include=None):
        ids = list(self.state)
        return {
            "ids": ids,
            "metadatas": [self.state[event_id]["metadata"] for event_id in ids],
        }


class FakeChroma:
    def __init__(self, collection_name, embedding_function, persist_directory):
        self.collection_name = collection_name
        self.persist_directory = persist_directory
        key = (persist_directory, collection_name)
        self.state = FAKE_COLLECTIONS.setdefault(key, {})
        self._collection = FakeCollection(self.state)
        self.add_calls: list[list[str]] = []
        self.deleted_ids: list[str] = []

    def add_texts(self, texts, metadatas, ids):
        self.add_calls.append(list(ids))
        for text, metadata, event_id in zip(texts, metadatas, ids):
            self.state[event_id] = {"text": text, "metadata": metadata}

    def delete(self, ids):
        self.deleted_ids.extend(ids)
        for event_id in ids:
            self.state.pop(event_id, None)


fake_chroma_module = types.ModuleType("langchain_chroma")
fake_chroma_module.Chroma = FakeChroma
fake_google_module = types.ModuleType("langchain_google_genai")
fake_google_module.GoogleGenerativeAIEmbeddings = FakeEmbeddings
sys.modules["langchain_chroma"] = fake_chroma_module
sys.modules["langchain_google_genai"] = fake_google_module

import rag


def make_event(event_id: str, title: str) -> dict:
    return {
        "id": event_id,
        "title": title,
        "description": "A test schedule event.",
        "event_type": "meeting",
        "date": "2026-12-15",
        "start_time": "10:00",
        "end_time": "11:00",
        "location": "Online",
        "status": "scheduled",
    }


class ChromaPersistenceTests(unittest.TestCase):
    def setUp(self) -> None:
        FAKE_COLLECTIONS.clear()
        self.temp_dir = tempfile.TemporaryDirectory()
        self.persist_dir = Path(self.temp_dir.name) / "chroma-index"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_collection_uses_configured_persistent_directory(self) -> None:
        with patch.dict(
            os.environ,
            {"CHROMA_PERSIST_DIRECTORY": str(self.persist_dir)},
        ):
            store = rag.create_vectorstore(
                [make_event("event_1", "Planning")],
                collection_name="schedule_visitor_a",
            )

        self.assertEqual(store.persist_directory, str(self.persist_dir.resolve()))
        self.assertTrue(self.persist_dir.exists())
        self.assertEqual(store.collection_name, "schedule_visitor_a")

    def test_unchanged_events_are_not_reembedded_on_next_request(self) -> None:
        events = [
            make_event("event_1", "Planning"),
            make_event("event_2", "Review"),
        ]
        with patch.dict(
            os.environ,
            {"CHROMA_PERSIST_DIRECTORY": str(self.persist_dir)},
        ):
            first = rag.create_vectorstore(events, "schedule_visitor_a")
            second = rag.create_vectorstore(events, "schedule_visitor_a")

        self.assertEqual(first.add_calls, [["event_1", "event_2"]])
        self.assertEqual(second.add_calls, [])

    def test_only_changed_and_new_events_are_upserted(self) -> None:
        with patch.dict(
            os.environ,
            {"CHROMA_PERSIST_DIRECTORY": str(self.persist_dir)},
        ):
            rag.create_vectorstore(
                [
                    make_event("event_1", "Planning"),
                    make_event("event_2", "Review"),
                ],
                "schedule_visitor_a",
            )
            second = rag.create_vectorstore(
                [
                    make_event("event_1", "Planning updated"),
                    make_event("event_3", "New Event"),
                ],
                "schedule_visitor_a",
            )

        self.assertEqual(second.add_calls, [["event_1", "event_3"]])
        self.assertIn("event_2", second.deleted_ids)
        self.assertEqual(set(second.state), {"event_1", "event_3"})

    def test_collections_remain_isolated_between_sessions(self) -> None:
        with patch.dict(
            os.environ,
            {"CHROMA_PERSIST_DIRECTORY": str(self.persist_dir)},
        ):
            rag.create_vectorstore(
                [make_event("event_1", "Visitor A event")],
                "schedule_visitor_a",
            )
            visitor_b = rag.create_vectorstore(
                [make_event("event_2", "Visitor B event")],
                "schedule_visitor_b",
            )

        self.assertEqual(set(visitor_b.state), {"event_2"})
        self.assertNotIn(
            (str(self.persist_dir.resolve()), "schedule_visitor_a"),
            {},
        )
        self.assertEqual(
            FAKE_COLLECTIONS[
                (str(self.persist_dir.resolve()), "schedule_visitor_a")
            ].keys(),
            {"event_1"},
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
