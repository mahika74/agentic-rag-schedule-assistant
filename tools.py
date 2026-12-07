
import re
import uuid

from datetime import date, datetime, timedelta

from langchain_core.tools import tool

from time_utils import local_today

from rag import sync_event_to_chroma


# ============================================================
# DATE/TIME HELPERS
# ============================================================

def resolve_date_from_query(
    query: str,
    timezone_name: str = "UTC",
    now: datetime | None = None,
):
    """Resolve relative and common explicit dates in the session timezone."""
    query_lower = query.lower()
    today = local_today(timezone_name, now=now)

    iso_match = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", query_lower)
    if iso_match:
        try:
            return date.fromisoformat(iso_match.group(1)).isoformat()
        except ValueError:
            return None

    if re.search(r"\bday after tomorrow\b", query_lower):
        return (today + timedelta(days=2)).isoformat()

    in_days_match = re.search(r"\bin\s+(\d{1,3})\s+days?\b", query_lower)
    if in_days_match:
        day_offset = int(in_days_match.group(1))
        return (today + timedelta(days=day_offset)).isoformat()

    if re.search(r"\btoday\b", query_lower):
        return today.isoformat()

    if re.search(r"\btomorrow\b", query_lower):
        return (today + timedelta(days=1)).isoformat()

    weekdays = {
        "monday": 0,
        "tuesday": 1,
        "wednesday": 2,
        "thursday": 3,
        "friday": 4,
        "saturday": 5,
        "sunday": 6,
    }

    for day_name, target_weekday in weekdays.items():
        if re.search(rf"\b{day_name}\b", query_lower):
            days_ahead = (target_weekday - today.weekday()) % 7
            next_week_match = re.search(rf"\bnext\s+{day_name}\b", query_lower)
            # "Next Friday" means the next upcoming Friday. If today is
            # already Friday, force it to the following week; otherwise use
            # the nearest matching weekday ahead. Bare/this-weekday can be today.
            if next_week_match and days_ahead == 0:
                days_ahead = 7
            return (today + timedelta(days=days_ahead)).isoformat()

    month_pattern = (
        r"\b("
        r"january|february|march|april|may|june|"
        r"july|august|september|october|november|december|"
        r"jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec"
        r")\s+(\d{1,2})"
        r"(?:,?\s+(\d{4}))?"
    )
    match = re.search(month_pattern, query_lower)
    if not match:
        return None

    month_map = {
        "january": 1, "jan": 1,
        "february": 2, "feb": 2,
        "march": 3, "mar": 3,
        "april": 4, "apr": 4,
        "may": 5,
        "june": 6, "jun": 6,
        "july": 7, "jul": 7,
        "august": 8, "aug": 8,
        "september": 9, "sep": 9, "sept": 9,
        "october": 10, "oct": 10,
        "november": 11, "nov": 11,
        "december": 12, "dec": 12,
    }

    month_name = match.group(1)
    year = int(match.group(3)) if match.group(3) else today.year
    try:
        target_date = date(year, month_map[month_name], int(match.group(2)))
        if match.group(3) is None and target_date < today:
            target_date = date(year + 1, month_map[month_name], target_date.day)
        return target_date.isoformat()
    except ValueError:
        return None


def get_time_range(query: str):

    query_lower = query.lower()

    if "morning" in query_lower:
        return "06:00", "12:00"

    if "afternoon" in query_lower:
        return "12:00", "17:00"

    if "evening" in query_lower:
        return "17:00", "21:00"

    if "night" in query_lower:
        return "21:00", "23:59"

    return None, None


def event_overlaps_range(
    event,
    range_start,
    range_end
):

    return (
        event["start_time"] < range_end
        and event["end_time"] > range_start
    )


def format_event(event):

    return (
        f"{event['title']} "
        f"({event['event_type']}) — "
        f"{event['date']} "
        f"{event['start_time']}-{event['end_time']} "
        f"at {event['location']}. "
        f"{event['description']}"
    )


# ============================================================
# GET SCHEDULE
# ============================================================

def get_schedule_logic(
    query,
    schedule_data,
    vectorstore,
    timezone_name: str = "UTC",
):

    query_lower = query.lower()

    target_date = resolve_date_from_query(query, timezone_name)

    range_start, range_end = get_time_range(query)

    # --------------------------------------------------------
    # Date + time range
    # --------------------------------------------------------

    if target_date and range_start and range_end:

        events = [
            event
            for event in schedule_data
            if (
                event["date"] == target_date
                and event_overlaps_range(
                    event,
                    range_start,
                    range_end
                )
            )
        ]

        if (
            "free" in query_lower
            or "available" in query_lower
        ):

            if not events:

                return (
                    f"You are free on {target_date} "
                    f"from {range_start} to {range_end}."
                )

            event_list = "\n".join(
                f"- {format_event(event)}"
                for event in events
            )

            return (
                f"You are not completely free on "
                f"{target_date} from "
                f"{range_start} to {range_end}.\n\n"
                f"Scheduled events:\n{event_list}"
            )

        if not events:

            return (
                f"No events found on {target_date} "
                f"from {range_start} to {range_end}."
            )

        return "\n".join(
            f"- {format_event(event)}"
            for event in events
        )

    # --------------------------------------------------------
    # Date only
    # --------------------------------------------------------

    if target_date:

        events = [
            event
            for event in schedule_data
            if event["date"] == target_date
        ]

        if not events:

            return (
                f"No events are scheduled on "
                f"{target_date}."
            )

        return "\n".join(
            f"- {format_event(event)}"
            for event in events
        )

    # --------------------------------------------------------
    # Semantic RAG
    # --------------------------------------------------------

    results = vectorstore.similarity_search(
        query,
        k=5
    )

    if not results:
        return (
            "No relevant schedule information "
            "was found."
        )

    return "\n".join(
        f"- {document.page_content}"
        for document in results
    )


@tool
def get_schedule(
    query: str
) -> str:
    """
    Retrieve relevant schedule information based
    on date, time, or natural-language query.
    """

    return get_schedule_logic(
        query,
        schedule_data,
        vectorstore
    )


# ============================================================
# VALIDATION
# ============================================================

def validate_date(date_string):

    try:
        datetime.strptime(
            date_string,
            "%Y-%m-%d"
        )

        return True

    except ValueError:

        return False


def validate_time(time_string):

    try:
        datetime.strptime(
            time_string,
            "%H:%M"
        )

        return True

    except ValueError:

        return False


# ============================================================
# ADD
# ============================================================

def add_schedule_event(
    title,
    description,
    event_type,
    event_date,
    start_time,
    end_time,
    location,
    status="scheduled",
    schedule_data=None,
    vectorstore=None,
    timezone_name: str = "UTC",
):

    # Preserve compatibility with the offline evaluator while allowing each
    # live request to supply its own isolated schedule and Chroma collection.
    if schedule_data is None:
        schedule_data = globals().get("schedule_data", [])
    if vectorstore is None:
        vectorstore = globals().get("vectorstore")

    if not isinstance(title, str) or not title.strip():
        return "Event title is required."
    if len(title.strip()) > 240:
        return "Event title must be 240 characters or fewer."
    if not isinstance(description, str) or len(description) > 4000:
        return "Event description must be 4000 characters or fewer."
    if not isinstance(event_type, str) or not event_type.strip() or len(event_type) > 80:
        return "Event type must be between 1 and 80 characters."
    if not isinstance(location, str) or len(location) > 240:
        return "Location must be 240 characters or fewer."
    if not isinstance(status, str) or not status.strip() or len(status) > 40:
        return "Status must be between 1 and 40 characters."

    if not validate_date(event_date):

        return (
            "Invalid date. "
            "Use YYYY-MM-DD format."
        )

    if not validate_time(start_time):

        return (
            "Invalid start time. "
            "Use HH:MM format."
        )

    if not validate_time(end_time):

        return (
            "Invalid end time. "
            "Use HH:MM format."
        )

    if start_time >= end_time:

        return (
            "Start time must be earlier "
            "than end time."
        )

    today = local_today(timezone_name)

    event_day = datetime.strptime(
        event_date,
        "%Y-%m-%d"
    ).date()

    if (
        event_day < today
        or event_day > today + timedelta(days=30)
    ):

        return (
            "The event must be within "
            "the next 30 days."
        )

    # --------------------------------------------------------
    # Conflict detection
    # --------------------------------------------------------

    conflicts = [
        event
        for event in schedule_data
        if (
            event["date"] == event_date
            and event["start_time"] < end_time
            and event["end_time"] > start_time
        )
    ]

    if conflicts:

        conflict_text = "\n".join(
            f"- {format_event(event)}"
            for event in conflicts
        )

        return (
            "Schedule conflict detected.\n\n"
            "Existing event(s):\n"
            f"{conflict_text}"
        )

    event_id = (
        "event_"
        + uuid.uuid4().hex[:8]
    )

    event = {
        "id": event_id,
        "title": title,
        "description": description,
        "event_type": event_type,
        "date": event_date,
        "start_time": start_time,
        "end_time": end_time,
        "location": location,
        "status": status
    }

    schedule_data.append(event)

    sync_event_to_chroma(
        vectorstore,
        event
    )

    return (
        f"Event added successfully.\n"
        f"Event ID: {event_id}\n"
        f"Title: {title}\n"
        f"Date: {event_date}\n"
        f"Time: {start_time}-{end_time}"
    )


# ============================================================
# FIND EVENT
# ============================================================

def find_event_by_query(
    query,
    vectorstore,
    schedule_data
):

    results = vectorstore.similarity_search(
        query,
        k=5
    )

    if not results:
        return None

    events_by_id = {
        event["id"]: event
        for event in schedule_data
    }

    # Preserve Chroma's relevance ranking when resolving a natural-language query.
    for document in results:
        event_id = document.metadata.get("event_id")
        if event_id in events_by_id:
            return events_by_id[event_id]

    return None


# ============================================================
# UPDATE
# ============================================================

def update_schedule_event(
    event_id,
    schedule_data,
    vectorstore,
    title=None,
    description=None,
    event_type=None,
    event_date=None,
    start_time=None,
    end_time=None,
    location=None,
    status=None,
    timezone_name: str = "UTC",
):
    """Update one event only after validating the complete proposed state.

    Validation is performed before mutation so a rejected update cannot leave
    the event partially changed. Updates are also checked against other
    events on the proposed date to prevent schedule overlaps.
    """
    event = next(
        (
            item
            for item in schedule_data
            if item["id"] == event_id
        ),
        None
    )

    if event is None:
        return f"No event found with ID: {event_id}"

    if title is not None and (not isinstance(title, str) or not title.strip() or len(title.strip()) > 240):
        return "Updated event title must be between 1 and 240 characters."
    if description is not None and (not isinstance(description, str) or len(description) > 4000):
        return "Updated event description must be 4000 characters or fewer."
    if event_type is not None and (not isinstance(event_type, str) or not event_type.strip() or len(event_type) > 80):
        return "Updated event type must be between 1 and 80 characters."
    if location is not None and (not isinstance(location, str) or len(location) > 240):
        return "Updated event location must be 240 characters or fewer."
    if status is not None and (not isinstance(status, str) or not status.strip() or len(status) > 40):
        return "Updated event status must be between 1 and 40 characters."

    new_date = event_date if event_date is not None else event["date"]
    new_start = start_time if start_time is not None else event["start_time"]
    new_end = end_time if end_time is not None else event["end_time"]

    if event_date is not None and not validate_date(event_date):
        return "Invalid date. Use YYYY-MM-DD format."

    if start_time is not None and not validate_time(start_time):
        return "Invalid start time. Use HH:MM format."

    if end_time is not None and not validate_time(end_time):
        return "Invalid end time. Use HH:MM format."

    if event_date is not None:
        today = local_today(timezone_name)
        proposed_day = datetime.strptime(new_date, "%Y-%m-%d").date()
        if proposed_day < today or proposed_day > today + timedelta(days=30):
            return "The event date must be within the next 30 days in your schedule timezone."

    if new_start >= new_end:
        return "Start time must be earlier than end time."

    conflicts = [
        other
        for other in schedule_data
        if (
            other["id"] != event_id
            and other["date"] == new_date
            and other["start_time"] < new_end
            and other["end_time"] > new_start
        )
    ]

    if conflicts:
        conflict_text = "\n".join(
            f"- {format_event(other)}"
            for other in conflicts
        )
        return (
            "Schedule conflict detected.\n\n"
            "Existing event(s):\n"
            f"{conflict_text}"
        )

    # Commit the update only after all validation has passed.
    event["date"] = new_date
    event["start_time"] = new_start
    event["end_time"] = new_end

    if title is not None:
        event["title"] = title
    if description is not None:
        event["description"] = description
    if event_type is not None:
        event["event_type"] = event_type
    if location is not None:
        event["location"] = location
    if status is not None:
        event["status"] = status

    sync_event_to_chroma(
        vectorstore,
        event
    )

    return (
        f"Event updated successfully.\n"
        f"Event ID: {event['id']}\n"
        f"Title: {event['title']}\n"
        f"Date: {event['date']}\n"
        f"Time: {event['start_time']}-{event['end_time']}"
    )

# ============================================================
# DELETE
# ============================================================

def delete_schedule_event(
    event_id,
    schedule_data,
    vectorstore
):

    event = next(
        (
            item
            for item in schedule_data
            if item["id"] == event_id
        ),
        None
    )

    if event is None:

        return (
            f"No event found with ID: "
            f"{event_id}"
        )

    schedule_data.remove(event)

    vectorstore.delete(
        ids=[event_id]
    )

    return (
        f"Event deleted successfully.\n"
        f"Event ID: {event_id}\n"
        f"Title: {event['title']}"
    )


# ============================================================
# SESSION-SCOPED SCHEDULE UPDATE LOGIC
# ============================================================

def update_schedule_logic(
    action: str,
    schedule_data: list[dict],
    vectorstore,
    event_id: str = None,
    query: str = None,
    title: str = None,
    description: str = None,
    event_type: str = None,
    event_date: str = None,
    start_time: str = None,
    end_time: str = None,
    location: str = None,
    status: str = None,
    timezone_name: str = "UTC",
) -> str:
    """Add, update, or delete events for the supplied visitor schedule."""
    action = action.upper().strip()

    if action == "ADD":
        if title is None:
            return "ADD requires a title."
        if event_date is None:
            return "ADD requires an event date."
        if start_time is None:
            return "ADD requires a start time."

        if description is None:
            description = f"Scheduled {event_type or 'event'}."
        if event_type is None:
            event_type = "meeting"
        if location is None:
            location = "Not specified"

        if end_time is None:
            try:
                start = datetime.strptime(start_time, "%H:%M")
            except ValueError:
                return "Invalid start time. Use HH:MM format."
            end = start + timedelta(hours=1)
            if end.date() != start.date():
                return (
                    "The default one-hour duration crosses midnight. "
                    "Provide an end time before midnight or choose an earlier start time."
                )
            end_time = end.strftime("%H:%M")

        return add_schedule_event(
            title,
            description,
            event_type,
            event_date,
            start_time,
            end_time,
            location,
            status or "scheduled",
            schedule_data=schedule_data,
            vectorstore=vectorstore,
            timezone_name=timezone_name,
        )

    if action == "UPDATE":
        if event_id is None:
            if query is None:
                return "UPDATE requires either event_id or query."
            event = find_event_by_query(query, vectorstore, schedule_data)
            if event is None:
                return "I could not find a matching schedule event."
            event_id = event["id"]

        return update_schedule_event(
            event_id,
            schedule_data,
            vectorstore,
            title,
            description,
            event_type,
            event_date,
            start_time,
            end_time,
            location,
            status,
            timezone_name,
        )

    if action == "DELETE":
        if event_id is None:
            if query is None:
                return "DELETE requires either event_id or query."
            event = find_event_by_query(query, vectorstore, schedule_data)
            if event is None:
                return "I could not find a matching schedule event."
            event_id = event["id"]

        return delete_schedule_event(event_id, schedule_data, vectorstore)

    return "Invalid action. Use ADD, UPDATE, or DELETE."


# ============================================================
# LEGACY TOOL WRAPPER FOR OFFLINE EVALUATION / DIRECT USE
# ============================================================

@tool
def update_schedule(
    action: str,
    event_id: str = None,
    query: str = None,
    title: str = None,
    description: str = None,
    event_type: str = None,
    event_date: str = None,
    start_time: str = None,
    end_time: str = None,
    location: str = None,
    status: str = None
) -> str:
    """Add, update, or delete entries in the currently bound sample schedule."""
    return update_schedule_logic(
        action=action,
        schedule_data=schedule_data,
        vectorstore=vectorstore,
        event_id=event_id,
        query=query,
        title=title,
        description=description,
        event_type=event_type,
        event_date=event_date,
        start_time=start_time,
        end_time=end_time,
        location=location,
        status=status,
    )
