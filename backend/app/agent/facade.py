"""Thin facade over the existing policywatch agent pipeline.

This is the service boundary the API calls. The summarisation/synthesis logic lives in the
policywatch package and is NOT reimplemented here - these functions only adapt inputs/outputs:

  summarise_document(url=... | content=..., month=...)  -> Summary
  generate_quarterly_report(documents, year, quarter)   -> markdown str
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import date
from typing import List, Optional, Sequence

from policywatch.config import Config, load_config
from policywatch.enrich import Enricher
from policywatch.extract import Extractor
from policywatch.models import Publication
from policywatch.sources.manual import _org_from_url
from policywatch.store import Entry
from policywatch.synthesis import synthesise_from_entries

# Light source-org detection for uploaded files (no URL to infer from).
_ORG_HINTS = [
    ("financial conduct authority", "FCA"),
    ("hm treasury", "HM Treasury"),
    ("bank of england", "Bank of England"),
    ("payment systems regulator", "PSR"),
    ("prudential regulation authority", "PRA"),
    ("open banking limited", "Industry Body"),
]


@dataclass
class Summary:
    """The pipeline's full output for one document."""

    url: str
    title: str
    source_org: str
    pub_type: str
    date_published: str
    month: str
    primary_theme: str
    sub_theme: str
    key_summary: str
    key_points: List[str] = field(default_factory=list)
    affected_segments: List[str] = field(default_factory=list)
    meaning: str = ""
    priority: str = "Medium"
    signal: str = ""
    notes: str = ""


def _month_label(month: str) -> str:
    try:
        y, m = month.split("-")
        return date(int(y), int(m), 1).strftime("%B %Y")
    except Exception:
        return ""


def _guess_org_from_text(text: str) -> str:
    head = (text or "")[:4000].lower()
    for needle, org in _ORG_HINTS:
        if needle in head:
            return org
    return "Other"


def summarise_document(
    url: Optional[str] = None,
    content: Optional[bytes] = None,
    filename: Optional[str] = None,
    month: str = "",
    cfg: Optional[Config] = None,
    enricher: Optional[Enricher] = None,
) -> Summary:
    """Run the existing extract -> enrich pipeline on a URL or an uploaded file."""
    if not url and content is None:
        raise ValueError("provide a url or file content")
    cfg = cfg or load_config()
    enricher = enricher or Enricher(cfg)

    if url:
        pub = Publication(source_org=_org_from_url(url), title=url, url=url)
        Extractor(cache_dir=cfg.cache_dir).populate(pub)
    else:
        name = filename or "upload.pdf"
        if name.lower().endswith(".pdf"):
            text, title = Extractor._pdf_text(content)
        else:
            text, title = Extractor._html_text(content)
        pseudo_url = f"upload://{hashlib.sha1(content).hexdigest()[:12]}/{name}"
        pub = Publication(
            source_org=_guess_org_from_text(text),
            title=title or name,
            url=pseudo_url,
            raw_text=text,
        )

    enrichment, _warnings = enricher.enrich(pub)
    if enrichment.title:
        pub.title = enrichment.title

    return Summary(
        url=pub.url,
        title=pub.title,
        source_org=pub.source_org,
        pub_type=pub.pub_type or "Other",
        date_published=pub.date_published or _month_label(month),
        month=month,
        primary_theme=enrichment.primary_theme,
        sub_theme=enrichment.sub_theme,
        key_summary=enrichment.key_summary,
        key_points=list(enrichment.key_points or []),
        affected_segments=list(enrichment.affected_segments or []),
        meaning=enrichment.relevance_to_ftw,
        priority=enrichment.relevance_rating,
        signal=enrichment.trend_signal_flag,
        notes=enrichment.notes,
    )


def generate_quarterly_report(
    documents: Sequence,  # objects with the Document fields (DB rows)
    year: int,
    quarter: int,
    cfg: Optional[Config] = None,
) -> str:
    """Synthesise the quarter's report from DB documents via the existing synthesiser."""
    cfg = cfg or load_config()
    entries = [
        Entry(
            id=d.id,
            status="published",
            source_org=d.source_org,
            title=d.title,
            url=d.url,
            pub_type=d.pub_type,
            date_published=d.date_published,
            primary_theme=d.primary_theme,
            sub_theme=d.sub_theme,
            key_summary=d.key_summary,
            key_points=list(d.key_points or []),
            affected_segments=list(d.affected_segments or []),
            relevance_to_ftw=d.meaning,
            relevance_rating=d.priority,
            trend_signal_flag=d.signal,
            notes=d.notes,
            month=d.month,
        )
        for d in documents
    ]
    return synthesise_from_entries(cfg, entries, year, quarter)
