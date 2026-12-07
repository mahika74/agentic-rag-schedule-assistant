"""Persistent, session-isolated schedule storage.

Local development defaults to SQLite. Set DATABASE_URL to a managed
PostgreSQL connection string in deployments where the app filesystem is
ephemeral.
"""
from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable
from urllib.parse import urlparse

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    create_engine,
    delete,
    event,
    inspect,
    select,
    text,
)
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column


class Base(DeclarativeBase):
    pass


class ScheduleSession(Base):
    __tablename__ = "schedule_sessions"

    session_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    timezone_name: Mapped[str] = mapped_column(String(64), default="UTC", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class ScheduleEvent(Base):
    __tablename__ = "schedule_events"
    __table_args__ = (
        UniqueConstraint("session_key", "event_id", name="uq_session_event"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_key: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("schedule_sessions.session_key", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    event_id: Mapped[str] = mapped_column(String(80), nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    event_type: Mapped[str] = mapped_column(String(80), default="event", nullable=False)
    event_date: Mapped[str] = mapped_column(String(10), index=True, nullable=False)
    start_time: Mapped[str] = mapped_column(String(5), nullable=False)
    end_time: Mapped[str] = mapped_column(String(5), nullable=False)
    location: Mapped[str] = mapped_column(String(240), default="Not specified", nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="scheduled", nullable=False)

    def to_dict(self) -> dict[str, str]:
        return {
            "id": self.event_id,
            "title": self.title,
            "description": self.description,
            "event_type": self.event_type,
            "date": self.event_date,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "location": self.location,
            "status": self.status,
        }


def resolve_database_url(database_url: str | None = None) -> str:
    url = (database_url or os.getenv("DATABASE_URL") or "").strip()
    if not url:
        local_path = Path(os.getenv("SCHEDULE_DB_PATH", "data/schedules.db"))
        local_path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{local_path.resolve().as_posix()}"

    # Render and several managed providers still supply the legacy postgres://
    # or postgresql:// schemes. Use the explicitly installed psycopg v3 driver.
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


class ScheduleRepository:
    """A small repository that persists events under an opaque session key."""

    def __init__(self, database_url: str | None = None) -> None:
        self.database_url = resolve_database_url(database_url)
        parsed = urlparse(self.database_url)
        url_config = make_url(self.database_url)
        connect_args = {"check_same_thread": False} if parsed.scheme == "sqlite" else {}
        if parsed.scheme == "sqlite" and url_config.database not in (None, ":memory:"):
            Path(url_config.database).expanduser().resolve().parent.mkdir(
                parents=True,
                exist_ok=True,
            )
        self.engine: Engine = create_engine(
            self.database_url,
            connect_args=connect_args,
            pool_pre_ping=True,
        )

        if parsed.scheme == "sqlite":
            @event.listens_for(self.engine, "connect")
            def enable_sqlite_integrity(dbapi_connection, _connection_record):
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.execute("PRAGMA journal_mode=WAL")
                cursor.close()

        Base.metadata.create_all(self.engine)

        # create_all does not alter existing tables. Apply this additive,
        # backwards-compatible migration for databases created by v1.2.
        columns = {
            column["name"]
            for column in inspect(self.engine).get_columns("schedule_sessions")
        }
        if "timezone_name" not in columns:
            with self.engine.begin() as connection:
                connection.execute(
                    text(
                        "ALTER TABLE schedule_sessions "
                        "ADD COLUMN timezone_name VARCHAR(64) NOT NULL DEFAULT 'UTC'"
                    )
                )

    @property
    def backend(self) -> str:
        return "postgresql" if self.database_url.startswith("postgresql+") else "sqlite"

    def health_check(self) -> bool:
        with self.engine.connect() as connection:
            connection.exec_driver_sql("SELECT 1")
        return True

    def load_or_create_schedule(
        self,
        session_key: str,
        seed_factory: Callable[[], list[dict]],
        timezone_name: str = "UTC",
    ) -> tuple[list[dict], str]:
        """Create a sample schedule once and keep its original timezone.

        An existing session with zero events remains empty. The timezone is
        selected when the browser session is first initialized and stays fixed
        so a device timezone change does not silently shift stored wall times.
        """
        with Session(self.engine) as db:
            with db.begin():
                owner = db.get(ScheduleSession, session_key)
                if owner is None:
                    owner = ScheduleSession(
                        session_key=session_key,
                        timezone_name=timezone_name,
                    )
                    db.add(owner)
                    db.flush()
                    for item in seed_factory():
                        db.add(
                            ScheduleEvent(
                                session_key=session_key,
                                event_id=item["id"],
                                title=item["title"],
                                description=item.get("description", ""),
                                event_type=item.get("event_type", "event"),
                                event_date=item["date"],
                                start_time=item["start_time"],
                                end_time=item["end_time"],
                                location=item.get("location", "Not specified"),
                                status=item.get("status", "scheduled"),
                            )
                        )
                    db.flush()

                rows = db.scalars(
                    select(ScheduleEvent)
                    .where(ScheduleEvent.session_key == session_key)
                    .order_by(
                        ScheduleEvent.event_date,
                        ScheduleEvent.start_time,
                        ScheduleEvent.event_id,
                    )
                ).all()
                return [row.to_dict() for row in rows], owner.timezone_name

    def save_schedule(self, session_key: str, schedule: list[dict]) -> None:
        """Upsert current events and remove events deleted during this request."""
        with Session(self.engine) as db:
            with db.begin():
                owner = db.get(ScheduleSession, session_key)
                if owner is None:
                    db.add(ScheduleSession(session_key=session_key))
                    db.flush()

                existing_rows = db.scalars(
                    select(ScheduleEvent).where(ScheduleEvent.session_key == session_key)
                ).all()
                existing = {row.event_id: row for row in existing_rows}
                incoming_ids = {str(item["id"]) for item in schedule}

                for event_id, row in existing.items():
                    if event_id not in incoming_ids:
                        db.delete(row)

                for item in schedule:
                    event_id = str(item["id"])
                    row = existing.get(event_id)
                    if row is None:
                        row = ScheduleEvent(session_key=session_key, event_id=event_id)
                        db.add(row)

                    row.title = str(item.get("title", "Untitled event"))
                    row.description = str(item.get("description", ""))
                    row.event_type = str(item.get("event_type", "event"))
                    row.event_date = str(item["date"])
                    row.start_time = str(item["start_time"])
                    row.end_time = str(item["end_time"])
                    row.location = str(item.get("location", "Not specified"))
                    row.status = str(item.get("status", "scheduled"))

    def close(self) -> None:
        self.engine.dispose()
