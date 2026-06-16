"""Background ingestion: run the agent pipeline on a created document row.

The API creates Document rows with status='processing' and schedules these jobs via
FastAPI BackgroundTasks. Each job runs the existing pipeline through the facade, then
moves the row to 'pending' (awaiting human review) or 'failed'.
"""

from __future__ import annotations

from typing import Optional

from ..agent.facade import summarise_document
from ..db import session_factory
from ..models import Document, FAILED, PENDING, quarter_of


def process_document(
    doc_id: str,
    url: Optional[str] = None,
    content: Optional[bytes] = None,
    filename: Optional[str] = None,
    month: str = "",
) -> None:
    try:
        summary = summarise_document(url=url, content=content, filename=filename, month=month)
    except Exception as exc:  # noqa: BLE001 - surface any pipeline failure on the row
        with session_factory() as session:
            doc = session.get(Document, doc_id)
            if doc:
                doc.status = FAILED
                doc.error = f"{type(exc).__name__}: {exc}"[:500]
                session.add(doc)
                session.commit()
        return

    with session_factory() as session:
        doc = session.get(Document, doc_id)
        if doc is None:
            return
        doc.url = summary.url or doc.url
        doc.title = summary.title
        doc.source_org = summary.source_org
        doc.pub_type = summary.pub_type
        doc.date_published = summary.date_published
        doc.month = summary.month or doc.month
        doc.quarter = quarter_of(doc.month)
        doc.primary_theme = summary.primary_theme
        doc.sub_theme = summary.sub_theme
        doc.key_summary = summary.key_summary
        doc.key_points = summary.key_points
        doc.affected_segments = summary.affected_segments
        doc.meaning = summary.meaning
        doc.priority = summary.priority
        doc.signal = summary.signal
        doc.notes = summary.notes
        doc.status = PENDING
        doc.error = ""
        session.add(doc)
        session.commit()
