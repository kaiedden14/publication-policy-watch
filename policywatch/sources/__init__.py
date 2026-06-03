"""Source connectors and the discovery aggregator."""

from __future__ import annotations

from datetime import date
from typing import List

from ..config import Config, REPO_ROOT
from ..models import Publication
from .base import Source, month_window
from .govuk import GovUkSource
from .manual import ManualSource
from .rss import RssSource

__all__ = ["Source", "month_window", "build_sources", "discover_month"]


def build_sources(cfg: Config) -> List[Source]:
    """Instantiate the enabled source connectors from config."""
    sources_cfg = cfg.get("sources", {})
    sources: List[Source] = []
    if sources_cfg.get("govuk", {}).get("enabled"):
        sources.append(GovUkSource(sources_cfg["govuk"]))
    if sources_cfg.get("rss", {}).get("enabled"):
        sources.append(RssSource(sources_cfg["rss"]))
    if sources_cfg.get("manual", {}).get("enabled"):
        sources.append(ManualSource(sources_cfg["manual"], REPO_ROOT))
    return sources


def discover_month(cfg: Config, year: int, month: int) -> List[Publication]:
    """Run every enabled source for the given month and de-duplicate by URL."""
    start, end = month_window(year, month)
    seen: set[str] = set()
    out: List[Publication] = []
    for source in build_sources(cfg):
        print(f"  discovering via {source.name}...")
        for pub in source.discover(start, end):
            key = (pub.url or pub.title).strip().lower()
            if key in seen:
                continue
            seen.add(key)
            out.append(pub)
    return out
