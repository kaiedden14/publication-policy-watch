"""Generic RSS/Atom connector (FCA, Bank of England, Open Banking Limited, etc.).

Robust to two real-world quirks found in regulator feeds:
  - non-standard date strings (FCA uses e.g. "Friday, May 29, 2026 - 05:02"), and
  - feeds that reject the default feedparser User-Agent.
Where a feed tags items with their kind (FCA tags "Policy statements", "Press Releases"),
those tags are mapped to the tracker's Publication Type vocabulary.

Note: RSS feeds carry only recent items, so they are ideal for current/ongoing discovery.
Historical back-fill of an older month relies on the gov.uk connector and the manual list.
"""

from __future__ import annotations

from datetime import date, datetime
from time import mktime
from typing import Iterable, Optional

import feedparser

from ..models import Publication
from .base import Source

_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15) policywatch/0.1 (+FinTechWest)"

# Extra date formats seen in regulator feeds (feedparser handles RFC822 itself).
_DATE_FORMATS = (
    "%A, %B %d, %Y - %H:%M",   # FCA: Friday, May 29, 2026 - 05:02
    "%A, %B %d, %Y",
    "%d %B %Y",
)

# Feed category/tag -> Publication Type.
_TAG_TYPE_MAP = {
    "press releases": "Press Release",
    "news stories": "News Story",
    "news": "News Story",
    "policy statements": "Policy Statement",
    "consultation papers": "Consultation Paper",
    "consultations": "Consultation Paper",
    "discussion papers": "Discussion Paper",
    "speeches": "Speech",
    "guidance": "Guidance",
    "finalised guidance": "Guidance",
    "research": "Research Report",
    "occasional papers": "Research Report",
    "working papers": "Research Report",
    "reports": "Research Report",
    "market studies": "Market Study",
    "dear ceo letters": "Dear CEO Letter",
}


class RssSource(Source):
    name = "rss"

    def __init__(self, cfg: dict):
        self.feeds = cfg.get("feeds", [])

    def discover(self, start: date, end: date) -> Iterable[Publication]:
        for feed in self.feeds:
            yield from self._discover_feed(feed, start, end)

    def _discover_feed(self, feed: dict, start: date, end: date) -> Iterable[Publication]:
        url = feed.get("url")
        source_org = feed.get("source_org", "Other")
        try:
            parsed = feedparser.parse(url, request_headers={"User-Agent": _UA})
        except Exception as exc:
            print(f"  [rss] warning: {feed.get('name', url)} failed: {exc}")
            return
        if not parsed.entries:
            print(f"  [rss] warning: {feed.get('name', url)} returned no entries")
            return

        for entry in parsed.entries:
            pub_date = self._entry_date(entry)
            if pub_date is None or not (start <= pub_date <= end):
                continue
            yield Publication(
                source_org=source_org,
                title=getattr(entry, "title", "").strip(),
                url=getattr(entry, "link", ""),
                pub_type=self._entry_type(entry),
                date_published=pub_date.isoformat(),
            )

    @staticmethod
    def _entry_date(entry) -> Optional[date]:
        # 1. feedparser's parsed struct (RFC822/ISO feeds).
        for attr in ("published_parsed", "updated_parsed"):
            t = getattr(entry, attr, None)
            if t:
                return datetime.fromtimestamp(mktime(t)).date()
        # 2. fall back to parsing the raw string with known custom formats.
        raw = entry.get("published") or entry.get("updated") or entry.get("date") or ""
        raw = raw.strip()
        for fmt in _DATE_FORMATS:
            try:
                return datetime.strptime(raw, fmt).date()
            except ValueError:
                continue
        return None

    @staticmethod
    def _entry_type(entry) -> Optional[str]:
        for tag in entry.get("tags", []) or []:
            term = (tag.get("term") or "").strip().lower()
            if term in _TAG_TYPE_MAP:
                return _TAG_TYPE_MAP[term]
        return None
