#!/usr/bin/env python3
"""Timezone-boundary tests for natural-language schedule dates."""
from __future__ import annotations

import sys
import types
import unittest
from datetime import date, datetime, timezone
from unittest.mock import patch

# Keep these tests independent from external Gemini and Chroma services.
langchain_core = types.ModuleType("langchain_core")
langchain_tools = types.ModuleType("langchain_core.tools")
langchain_tools.tool = lambda fn: fn
langchain_core.tools = langchain_tools
sys.modules.setdefault("langchain_core", langchain_core)
sys.modules.setdefault("langchain_core.tools", langchain_tools)

rag_stub = types.ModuleType("rag")
rag_stub.sync_event_to_chroma = lambda _store, _event: None
sys.modules.setdefault("rag", rag_stub)

import tools
import schedule_data
from time_utils import local_today, normalize_timezone_name


class TimezoneScheduleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.utc_now = datetime(2026, 12, 6, 19, 0, tzinfo=timezone.utc)

    def test_local_date_changes_at_timezone_midnight_not_server_midnight(self) -> None:
        self.assertEqual(
            local_today("Asia/Kolkata", now=self.utc_now),
            date(2026, 12, 7),
        )
        self.assertEqual(
            local_today("America/Los_Angeles", now=self.utc_now),
            date(2026, 12, 6),
        )

    def test_today_and_tomorrow_use_session_timezone(self) -> None:
        self.assertEqual(
            tools.resolve_date_from_query(
                "What do I have today?",
                "Asia/Kolkata",
                now=self.utc_now,
            ),
            "2026-12-07",
        )
        self.assertEqual(
            tools.resolve_date_from_query(
                "What do I have tomorrow?",
                "Asia/Kolkata",
                now=self.utc_now,
            ),
            "2026-12-08",
        )

    def test_explicit_iso_and_in_n_days_dates_are_recognized(self) -> None:
        self.assertEqual(
            tools.resolve_date_from_query(
                "Show events on 2026-12-25",
                "Asia/Kolkata",
                now=self.utc_now,
            ),
            "2026-12-25",
        )
        self.assertEqual(
            tools.resolve_date_from_query(
                "Show events in 3 days",
                "Asia/Kolkata",
                now=self.utc_now,
            ),
            "2026-12-10",
        )

    def test_invalid_timezone_falls_back_to_utc(self) -> None:
        self.assertEqual(normalize_timezone_name("Not/A_Real_Zone"), "UTC")
        self.assertEqual(normalize_timezone_name(None), "UTC")
        self.assertEqual(normalize_timezone_name("Asia/Kolkata"), "Asia/Kolkata")

    def test_add_rejects_dates_that_are_past_in_the_session_timezone(self) -> None:
        schedule = []
        store = object()
        with patch("tools.local_today", return_value=date(2026, 12, 7)):
            result = tools.add_schedule_event(
                "Yesterday's meeting",
                "Should be rejected.",
                "meeting",
                "2026-12-06",
                "10:00",
                "11:00",
                "Online",
                schedule_data=schedule,
                vectorstore=store,
                timezone_name="Asia/Kolkata",
            )
        self.assertIn("next 30 days", result)
        self.assertEqual(schedule, [])

    def test_add_accepts_future_dates_in_the_session_timezone(self) -> None:
        schedule = []
        store = object()
        with patch("tools.local_today", return_value=date(2026, 12, 7)):
            result = tools.add_schedule_event(
                "Tomorrow's meeting",
                "Should be accepted.",
                "meeting",
                "2026-12-08",
                "10:00",
                "11:00",
                "Online",
                schedule_data=schedule,
                vectorstore=store,
                timezone_name="Asia/Kolkata",
            )
        self.assertIn("Event added successfully", result)
        self.assertEqual(len(schedule), 1)
        self.assertEqual(schedule[0]["date"], "2026-12-08")

    def test_update_rejects_past_date_without_mutating_event(self) -> None:
        event = {
            "id": "event_001",
            "title": "Planning Meeting",
            "description": "Original.",
            "event_type": "meeting",
            "date": "2026-12-08",
            "start_time": "10:00",
            "end_time": "11:00",
            "location": "Online",
            "status": "scheduled",
        }
        schedule = [event]
        before = dict(event)
        with patch("tools.local_today", return_value=date(2026, 12, 7)):
            result = tools.update_schedule_event(
                "event_001",
                schedule,
                object(),
                event_date="2026-12-06",
                timezone_name="Asia/Kolkata",
            )
        self.assertIn("within the next 30 days", result)
        self.assertEqual(event, before)

    def test_add_rejects_oversized_event_fields(self) -> None:
        schedule = []
        result = tools.add_schedule_event(
            "T" * 241,
            "Description",
            "meeting",
            "2026-12-08",
            "10:00",
            "11:00",
            "Online",
            schedule_data=schedule,
            vectorstore=object(),
        )
        self.assertIn("240 characters", result)
        self.assertEqual(schedule, [])


    def test_weekday_phrases_distinguish_this_and_next_week(self) -> None:
        friday = datetime(2026, 12, 11, 10, 0, tzinfo=timezone.utc)
        self.assertEqual(
            tools.resolve_date_from_query("this Friday", "UTC", now=friday),
            "2026-12-11",
        )
        self.assertEqual(
            tools.resolve_date_from_query("Friday", "UTC", now=friday),
            "2026-12-11",
        )
        self.assertEqual(
            tools.resolve_date_from_query("next Friday", "UTC", now=friday),
            "2026-12-18",
        )

    def test_implicit_one_hour_event_cannot_cross_midnight(self) -> None:
        with patch("tools.local_today", return_value=date(2026, 12, 7)):
            result = tools.update_schedule_logic(
                action="ADD",
                schedule_data=[],
                vectorstore=object(),
                title="Late meeting",
                event_date="2026-12-08",
                start_time="23:30",
                timezone_name="UTC",
            )
        self.assertIn("crosses midnight", result)


    def test_seed_schedule_uses_session_local_date(self) -> None:
        with patch("schedule_data.local_today", return_value=date(2026, 12, 7)):
            seeded = schedule_data.create_schedule("Asia/Kolkata")
        self.assertEqual(seeded[0]["date"], "2026-12-07")
        self.assertEqual(seeded[-1]["date"], "2027-01-06")


    def test_next_weekday_means_next_upcoming_matching_day(self) -> None:
        tuesday = datetime(2026, 12, 8, 10, 0, tzinfo=timezone.utc)
        self.assertEqual(
            tools.resolve_date_from_query("next Friday", "UTC", now=tuesday),
            "2026-12-11",
        )
        self.assertEqual(
            tools.resolve_date_from_query("this Friday", "UTC", now=tuesday),
            "2026-12-11",
        )
        self.assertEqual(
            tools.resolve_date_from_query("Friday", "UTC", now=tuesday),
            "2026-12-11",
        )


    def test_next_friday_from_tuesday_is_this_week_not_two_weeks_away(self) -> None:
        tuesday = datetime(2026, 12, 8, 10, 0, tzinfo=timezone.utc)
        self.assertEqual(
            tools.resolve_date_from_query("next Friday", "UTC", now=tuesday),
            "2026-12-11",
        )
        self.assertEqual(
            tools.resolve_date_from_query("this Friday", "UTC", now=tuesday),
            "2026-12-11",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
