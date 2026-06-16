"""Database engine and session management."""

from __future__ import annotations

from pathlib import Path
from typing import Iterator

from sqlmodel import Session, SQLModel, create_engine

from .config import database_url

_engine = None


def get_engine():
    global _engine
    if _engine is None:
        url = database_url()
        if url.startswith("sqlite"):
            # Ensure the parent directory exists for file-backed SQLite.
            path = url.replace("sqlite:///", "")
            if path and path != ":memory:":
                Path(path).parent.mkdir(parents=True, exist_ok=True)
            # Background tasks run in worker threads; allow cross-thread use.
            _engine = create_engine(url, connect_args={"check_same_thread": False})
        else:
            # Postgres (Neon/Supabase/etc.). Normalise the common 'postgresql://' and
            # 'postgres://' forms to the psycopg v3 driver we ship, and keep connections
            # healthy on free-tier hosts that drop idle connections.
            if url.startswith("postgres://"):
                url = "postgresql+psycopg://" + url[len("postgres://"):]
            elif url.startswith("postgresql://"):
                url = "postgresql+psycopg://" + url[len("postgresql://"):]
            _engine = create_engine(url, pool_pre_ping=True)
    return _engine


def reset_engine() -> None:
    """Used by tests to point at a fresh database."""
    global _engine
    _engine = None


def init_db() -> None:
    from . import models  # noqa: F401 - register tables

    SQLModel.metadata.create_all(get_engine())


def get_session() -> Iterator[Session]:
    with Session(get_engine()) as session:
        yield session


def session_factory() -> Session:
    """A standalone session for background jobs (not request-scoped)."""
    return Session(get_engine())
