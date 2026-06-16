"""Seed the database from the committed snapshot if it is empty.

Used on first boot of a fresh (e.g. hosted Postgres) database so the deployed app shows the
real documents without a manual import step. Idempotent: does nothing once any document exists.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from sqlmodel import Session, select

from .db import get_engine
from .models import Document, quarter_of

SEED_FILE = Path(__file__).resolve().parent.parent / "seed" / "seed_documents.json"


def _dt(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def seed_if_empty() -> int:
    """Insert seed documents only if the table is empty. Returns the number inserted."""
    if not SEED_FILE.exists():
        return 0
    with Session(get_engine()) as session:
        if session.exec(select(Document).limit(1)).first() is not None:
            return 0  # already has data
        entries = json.loads(SEED_FILE.read_text(encoding="utf-8"))
        count = 0
        for e in entries:
            month = e.get("month", "")
            doc = Document(
                id=e.get("id"),
                url=e.get("url", ""),
                title=e.get("title", ""),
                source_org=e.get("source_org", ""),
                pub_type=e.get("pub_type", "") or "Other",
                date_published=e.get("date_published", ""),
                month=month,
                quarter=quarter_of(month),
                primary_theme=e.get("primary_theme", ""),
                sub_theme=e.get("sub_theme", ""),
                key_summary=e.get("key_summary", ""),
                key_points=list(e.get("key_points") or []),
                affected_segments=list(e.get("affected_segments") or []),
                meaning=e.get("relevance_to_ftw", ""),
                priority=e.get("relevance_rating", "") or "Medium",
                signal=e.get("trend_signal_flag", ""),
                notes=e.get("notes", ""),
                status=e.get("status", "pending"),
                approved_by=e.get("approved_by", ""),
            )
            if _dt(e.get("discovered_at")):
                doc.created_at = _dt(e.get("discovered_at"))
            doc.published_at = _dt(e.get("published_at"))
            session.add(doc)
            count += 1
        session.commit()
        return count
