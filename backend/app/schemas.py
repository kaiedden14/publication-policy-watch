"""Pydantic request/response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


# --- documents -------------------------------------------------------------
class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    url: str
    title: str
    source_org: str
    pub_type: str
    date_published: str
    month: str
    quarter: str
    primary_theme: str
    sub_theme: str
    key_summary: str
    key_points: List[str]
    affected_segments: List[str]
    meaning: str
    priority: str
    signal: str
    notes: str
    status: str
    error: str
    approved_by: str
    created_at: datetime
    published_at: Optional[datetime] = None


class DocumentListOut(BaseModel):
    items: List[DocumentOut]
    total: int
    page: int
    page_size: int


class CreateDocumentsIn(BaseModel):
    urls: List[str] = Field(min_length=1)
    month: str = Field(pattern=r"^\d{4}-\d{2}$", description="YYYY-MM")


class CreateDocumentsOut(BaseModel):
    created: List[DocumentOut]
    skipped: List[str]  # URLs already present


class ReviewIn(BaseModel):
    approver: str = "admin"


# --- timeline ----------------------------------------------------------------
class TimelineDoc(BaseModel):
    id: str
    title: str
    source_org: str
    sub_theme: str
    affected_segments: List[str]
    priority: str
    key_summary: str
    change: str               # "new" | "continues"
    related_ids: List[str]


class TimelineMonth(BaseModel):
    month: str                # "2026-04"
    label: str                # "April 2026"
    documents: List[TimelineDoc]


class TimelineQuarter(BaseModel):
    quarter: str              # "2026-Q2"
    months: List[TimelineMonth]


class TimelineOut(BaseModel):
    quarters: List[TimelineQuarter]


# --- reports -----------------------------------------------------------------
class CreateReportIn(BaseModel):
    year: int = Field(ge=2020, le=2035)
    quarter: int = Field(ge=1, le=4)


class ReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    year: int
    quarter: int
    status: str
    content_md: str
    error: str
    created_at: datetime


# --- stats ---------------------------------------------------------------
class Deadline(BaseModel):
    date: str                 # ISO date
    label: str                # the key point / sentence containing the deadline
    document_id: str
    document_title: str


class SeriesPoint(BaseModel):
    name: str
    count: int


class ActivityItem(BaseModel):
    id: str
    title: str
    source_org: str
    status: str
    created_at: datetime


class StatsOut(BaseModel):
    total_documents: int
    published: int
    pending_review: int
    processing: int
    failed: int
    themes_flagged: int
    by_month: List[SeriesPoint]
    by_segment: List[SeriesPoint]
    upcoming_deadlines: List[Deadline]
    recent_activity: List[ActivityItem]


# --- meta ----------------------------------------------------------------
class MetaOut(BaseModel):
    segments: List[str]
    themes: List[str]
    sources: List[str]
    priorities: List[str]
    quarters: List[str]       # quarters present in the data
    statuses: List[str]
