#!/usr/bin/env python3
"""Regression tests for persistent and isolated browser-session schedules."""
from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path

from database import ScheduleRepository


def seed_events() -> list[dict]:
    return [
        {
            "id": "sample_001",
            "title": "Sample Planning Meeting",
            "description": "Initial sample schedule entry.",
            "event_type": "meeting",
            "date": date.today().isoformat(),
            "start_time": "10:00",
            "end_time": "11:00",
            "location": "Online",
            "status": "scheduled",
        }
    ]


class ScheduleRepositoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "schedules.db"
        self.database_url = f"sqlite:///{self.database_path.as_posix()}"
        self.repository = ScheduleRepository(self.database_url)
        self.session_a = "a" * 64
        self.session_b = "b" * 64

    def tearDown(self) -> None:
        self.repository.close()
        self.temp_dir.cleanup()

    def test_two_sessions_do_not_share_events(self) -> None:
        schedule_a, timezone_a = self.repository.load_or_create_schedule(self.session_a, seed_events, "Asia/Kolkata")
        schedule_b, timezone_b = self.repository.load_or_create_schedule(self.session_b, seed_events, "Europe/London")

        schedule_a[0]["title"] = "Private Session A Update"
        self.repository.save_schedule(self.session_a, schedule_a)

        reloaded_a, reloaded_timezone_a = self.repository.load_or_create_schedule(self.session_a, seed_events, "UTC")
        reloaded_b, reloaded_timezone_b = self.repository.load_or_create_schedule(self.session_b, seed_events, "UTC")

        self.assertEqual(reloaded_a[0]["title"], "Private Session A Update")
        self.assertEqual(reloaded_b[0]["title"], "Sample Planning Meeting")
        self.assertEqual(len(reloaded_a), 1)
        self.assertEqual(len(reloaded_b), 1)
        self.assertEqual(timezone_a, "Asia/Kolkata")
        self.assertEqual(timezone_b, "Europe/London")
        self.assertEqual(reloaded_timezone_a, "Asia/Kolkata")
        self.assertEqual(reloaded_timezone_b, "Europe/London")

    def test_changes_survive_repository_reinitialization(self) -> None:
        schedule, _timezone = self.repository.load_or_create_schedule(self.session_a, seed_events)
        schedule.append({
            "id": "added_002",
            "title": "Persisted Follow-up",
            "description": "Created during the test.",
            "event_type": "task",
            "date": date.today().isoformat(),
            "start_time": "12:00",
            "end_time": "12:30",
            "location": "Home",
            "status": "scheduled",
        })
        self.repository.save_schedule(self.session_a, schedule)
        self.repository.close()

        reopened = ScheduleRepository(self.database_url)
        try:
            loaded, timezone_name = reopened.load_or_create_schedule(self.session_a, seed_events)
            self.assertEqual(len(loaded), 2)
            self.assertEqual(loaded[1]["id"], "added_002")
            self.assertEqual(loaded[1]["title"], "Persisted Follow-up")
            self.assertEqual(timezone_name, "UTC")
        finally:
            reopened.close()

    def test_deleting_all_events_does_not_reseed_session(self) -> None:
        self.repository.load_or_create_schedule(self.session_a, seed_events)
        self.repository.save_schedule(self.session_a, [])

        def should_not_seed() -> list[dict]:
            self.fail("Existing empty sessions must not be re-seeded.")
            return []

        loaded, timezone_name = self.repository.load_or_create_schedule(self.session_a, should_not_seed)
        self.assertEqual(loaded, [])
        self.assertEqual(timezone_name, "UTC")

    def test_update_and_delete_are_persisted(self) -> None:
        schedule, _timezone = self.repository.load_or_create_schedule(self.session_a, seed_events)
        schedule[0]["title"] = "Updated title"
        schedule.append({
            **seed_events()[0],
            "id": "temporary_003",
            "title": "Temporary entry",
            "start_time": "13:00",
            "end_time": "13:30",
        })
        self.repository.save_schedule(self.session_a, schedule)

        schedule, _timezone = self.repository.load_or_create_schedule(self.session_a, seed_events)
        schedule = [event for event in schedule if event["id"] != "temporary_003"]
        self.repository.save_schedule(self.session_a, schedule)

        loaded, _timezone = self.repository.load_or_create_schedule(self.session_a, seed_events)
        self.assertEqual(len(loaded), 1)
        self.assertEqual(loaded[0]["title"], "Updated title")

    def test_database_url_accepts_postgres_schemes(self) -> None:
        from database import resolve_database_url

        self.assertTrue(
            resolve_database_url("postgres://user:pass@host:5432/db").startswith(
                "postgresql+psycopg://"
            )
        )
        self.assertTrue(
            resolve_database_url("postgresql://user:pass@host:5432/db").startswith(
                "postgresql+psycopg://"
            )
        )


    def test_existing_database_gets_timezone_column(self) -> None:
        import sqlite3

        legacy_path = Path(self.temp_dir.name) / "legacy.db"
        with sqlite3.connect(legacy_path) as connection:
            connection.execute(
                "CREATE TABLE schedule_sessions ("
                "session_key VARCHAR(64) PRIMARY KEY, "
                "created_at DATETIME NOT NULL)"
            )

        legacy = ScheduleRepository(f"sqlite:///{legacy_path.as_posix()}")
        try:
            with sqlite3.connect(legacy_path) as connection:
                columns = {
                    row[1]
                    for row in connection.execute(
                        "PRAGMA table_info(schedule_sessions)"
                    ).fetchall()
                }
            self.assertIn("timezone_name", columns)
        finally:
            legacy.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
