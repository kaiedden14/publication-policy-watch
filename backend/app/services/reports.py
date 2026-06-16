"""Background quarterly-report generation via the agent facade."""

from __future__ import annotations

from sqlmodel import select

from ..agent.facade import generate_quarterly_report
from ..db import session_factory
from ..models import Document, PUBLISHED, READY, REPORT_FAILED, Report


def _quarter_str(year: int, quarter: int) -> str:
    return f"{year}-Q{quarter}"


def generate_report_job(report_id: str, year: int, quarter: int) -> None:
    with session_factory() as session:
        docs = [
            d for d in session.exec(select(Document)).all()
            if d.status == PUBLISHED and d.quarter == _quarter_str(year, quarter)
        ]
    try:
        content = generate_quarterly_report(docs, year, quarter)
        status, error = READY, ""
    except Exception as exc:  # noqa: BLE001
        content, status, error = "", REPORT_FAILED, f"{type(exc).__name__}: {exc}"[:500]

    with session_factory() as session:
        report = session.get(Report, report_id)
        if report:
            report.content_md = content
            report.status = status
            report.error = error
            session.add(report)
            session.commit()
