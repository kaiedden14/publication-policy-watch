"""Timeline grouping with simple change indicators.

Published documents grouped quarter -> month (chronological). For each document, earlier
documents sharing its sub_theme are linked as related_ids; the change badge is "new" for
the first appearance of a thread and "continues" thereafter.
"""

from __future__ import annotations

from datetime import date
from typing import List

from ..models import Document
from ..schemas import TimelineDoc, TimelineMonth, TimelineOut, TimelineQuarter


def _month_label(month: str) -> str:
    try:
        y, m = month.split("-")
        return date(int(y), int(m), 1).strftime("%B %Y")
    except Exception:
        return month


def build_timeline(documents: List[Document]) -> TimelineOut:
    docs = sorted(
        (d for d in documents if d.month),
        key=lambda d: (d.month, d.created_at.isoformat() if d.created_at else ""),
    )

    seen_by_theme: dict[str, list[Document]] = {}
    timeline_docs: dict[str, TimelineDoc] = {}
    for d in docs:
        earlier = [e for e in seen_by_theme.get(d.sub_theme, []) if e.month < d.month]
        timeline_docs[d.id] = TimelineDoc(
            id=d.id,
            title=d.title,
            source_org=d.source_org,
            sub_theme=d.sub_theme,
            affected_segments=list(d.affected_segments or []),
            priority=d.priority,
            key_summary=d.key_summary,
            change="continues" if earlier else "new",
            related_ids=[e.id for e in earlier[-3:]],
        )
        seen_by_theme.setdefault(d.sub_theme, []).append(d)

    quarters: list[TimelineQuarter] = []
    for d in docs:
        q = d.quarter or "unknown"
        if not quarters or quarters[-1].quarter != q:
            quarters.append(TimelineQuarter(quarter=q, months=[]))
        months = quarters[-1].months
        if not months or months[-1].month != d.month:
            months.append(TimelineMonth(month=d.month, label=_month_label(d.month), documents=[]))
        months[-1].documents.append(timeline_docs[d.id])

    return TimelineOut(quarters=quarters)
