"""The human-review gate.

`discover` writes a candidates CSV (one row per found publication). You edit the `include`
column (yes/no), then `enrich-log` processes only the included rows. This is the
"auto-find, you approve" model - the human stays in control of what enters the tracker.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Callable, List, Optional

from .models import Publication

FIELDS = ["include", "suggested", "source_org", "date_published", "pub_type", "title", "url"]
_TRUE = {"yes", "y", "true", "1", "x", "include"}


def write_candidates(
    path: Path,
    pubs: List[Publication],
    include_fn: Optional[Callable[[Publication], bool]] = None,
) -> None:
    """Write candidates with the `include` box left UNticked - you tick what to enrich.
    `include_fn` (the relevance pre-filter) only fills the read-only `suggested` column as
    guidance; it never pre-includes anything."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        for p in pubs:
            suggested = include_fn(p) if include_fn else False
            writer.writerow(
                {
                    "include": "",  # unticked by default - you decide
                    "suggested": "yes" if suggested else "no",
                    "source_org": p.source_org,
                    "date_published": p.date_published or "",
                    "pub_type": p.pub_type or "",
                    "title": p.title,
                    "url": p.url,
                }
            )


def read_included(path: Path) -> List[Publication]:
    pubs: List[Publication] = []
    with open(path, "r", newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if str(row.get("include", "")).strip().lower() not in _TRUE:
                continue
            pubs.append(
                Publication(
                    source_org=row.get("source_org", "Other").strip() or "Other",
                    title=row.get("title", "").strip(),
                    url=row.get("url", "").strip(),
                    pub_type=(row.get("pub_type") or "").strip() or None,
                    date_published=(row.get("date_published") or "").strip() or None,
                )
            )
    return pubs
