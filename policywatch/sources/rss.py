"""Generic RSS/Atom connector (e.g. Bank of England, FCA news feeds).

Uses feedparser, which tolerates both RSS and Atom. Each configured feed declares the
Source Organisation it maps to. Entries are filtered to the requested date window.
"""

from __future__ import annotations

from datetime import date, datetime
from time import mktime
from typing import Iterable

import feedparser

from ..models import Publication
from .base import Source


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
            parsed = feedparser.parse(url)
        except Exception as exc:  # feedparser rarely raises, but be safe
            print(f"  [rss] warning: {feed.get('name', url)} failed: {exc}")
            return
        if getattr(parsed, "bozo", 0) and not parsed.entries:
            print(f"  [rss] warning: {feed.get('name', url)} returned no entries")
            return

        for entry in parsed.entries:
            pub_date = self._entry_date(entry)
            if pub_date is None:
                continue
            if not (start <= pub_date <= end):
                continue
            yield Publication(
                source_org=source_org,
                title=getattr(entry, "title", "").strip(),
                url=getattr(entry, "link", ""),
                pub_type=None,  # inferred later by the enricher / left to "Other"
                date_published=pub_date.isoformat(),
            )

    @staticmethod
    def _entry_date(entry) -> date | None:
        for attr in ("published_parsed", "updated_parsed"):
            t = getattr(entry, attr, None)
            if t:
                return datetime.fromtimestamp(mktime(t)).date()
        return None
