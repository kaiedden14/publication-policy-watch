"""SQLModel tables.

Field naming note: the UI/API name for the High/Medium/Low rating is `priority` and the
"what this means for you" statement is `meaning` (the legacy JSON store called these
relevance_rating / relevance_to_ftw - mapped on import).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import JSON, Column  # type: ignore[reportMissingImports]
from sqlmodel import Field, SQLModel  # type: ignore[reportMissingImports]

# Document status lifecycle.
PROCESSING = "processing"
PENDING = "pending"
PUBLISHED = "published"
REJECTED = "rejected"
FAILED = "failed"
DOC_STATUSES = (PROCESSING, PENDING, PUBLISHED, REJECTED, FAILED)

# Report status lifecycle.
GENERATING = "generating"
READY = "ready"
REPORT_FAILED = "failed"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_id() -> str:
    return uuid.uuid4().hex[:12]


def quarter_of(month: str) -> str:
    """'2026-04' -> '2026-Q2'. Empty string if unparseable."""
    try:
        y, m = month.split("-")
        return f"{int(y)}-Q{(int(m) - 1) // 3 + 1}"
    except Exception:
        return ""


class Document(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    url: str = Field(index=True, unique=True)
    title: str = ""
    source_org: str = Field(default="", index=True)
    pub_type: str = ""
    date_published: str = ""              # human label, e.g. "April 2026"
    month: str = Field(default="", index=True)    # "2026-04"
    quarter: str = Field(default="", index=True)  # "2026-Q2"
    primary_theme: str = ""
    sub_theme: str = Field(default="", index=True)
    key_summary: str = ""
    key_points: List[str] = Field(default_factory=list, sa_column=Column(JSON))
    affected_segments: List[str] = Field(default_factory=list, sa_column=Column(JSON))
    meaning: str = ""                     # "What this means for you"
    priority: str = Field(default="Medium", index=True)
    signal: str = ""
    notes: str = ""
    status: str = Field(default=PROCESSING, index=True)
    error: str = ""
    approved_by: str = ""
    created_at: datetime = Field(default_factory=utcnow)
    published_at: Optional[datetime] = None


class Report(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    year: int = Field(index=True)
    quarter: int = Field(index=True)      # 1-4
    status: str = Field(default=GENERATING)
    content_md: str = ""
    error: str = ""
    created_at: datetime = Field(default_factory=utcnow)
