"""Dashboard statistics, including the v1 deadline heuristic.

Deadlines are found by scanning published documents' key points and meaning text for
British-format dates ("3 June 2026", "25 October 2027"); future dates become upcoming
deadlines with the containing sentence as the label. This is a heuristic - structured
deadline extraction by the model is a later enhancement.
"""

from __future__ import annotations

import re
from collections import Counter
from datetime import date, datetime
from typing import List

from ..models import Document, FAILED, PENDING, PROCESSING, PUBLISHED
from ..schemas import ActivityItem, Deadline, SeriesPoint, StatsOut

_DATE_RE = re.compile(
    r"\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|"
    r"October|November|December)\s+(\d{4})\b"
)


def _find_deadlines(doc: Document, today: date) -> List[Deadline]:
    found: List[Deadline] = []
    texts = list(doc.key_points or []) + ([doc.meaning] if doc.meaning else [])
    for text in texts:
        for m in _DATE_RE.finditer(text):
            try:
                when = datetime.strptime(" ".join(m.groups()), "%d %B %Y").date()
            except ValueError:
                continue
            if when >= today:
                found.append(
                    Deadline(
                        date=when.isoformat(),
                        label=text.strip()[:180],
                        document_id=doc.id,
                        document_title=doc.title,
                    )
                )
    return found


def build_stats(documents: List[Document], today: date | None = None) -> StatsOut:
    today = today or date.today()
    by_status = Counter(d.status for d in documents)
    published = [d for d in documents if d.status == PUBLISHED]

    month_counts = Counter(d.month for d in published if d.month)
    seg_counts: Counter[str] = Counter()
    for d in published:
        for s in d.affected_segments or []:
            seg_counts[s] += 1

    deadlines: List[Deadline] = []
    for d in published:
        deadlines.extend(_find_deadlines(d, today))
    # De-dupe identical (date, document) pairs, keep soonest first.
    seen = set()
    unique: List[Deadline] = []
    for dl in sorted(deadlines, key=lambda x: x.date):
        key = (dl.date, dl.document_id)
        if key not in seen:
            seen.add(key)
            unique.append(dl)

    recent = sorted(documents, key=lambda d: d.created_at, reverse=True)[:6]

    return StatsOut(
        total_documents=len(documents),
        published=by_status.get(PUBLISHED, 0),
        pending_review=by_status.get(PENDING, 0),
        processing=by_status.get(PROCESSING, 0),
        failed=by_status.get(FAILED, 0),
        themes_flagged=len({d.sub_theme for d in published if d.sub_theme}),
        by_month=[SeriesPoint(name=m, count=c) for m, c in sorted(month_counts.items())],
        by_segment=[SeriesPoint(name=s, count=c) for s, c in seg_counts.most_common()],
        upcoming_deadlines=unique[:8],
        recent_activity=[
            ActivityItem(
                id=d.id, title=d.title or d.url, source_org=d.source_org,
                status=d.status, created_at=d.created_at,
            )
            for d in recent
        ],
    )
