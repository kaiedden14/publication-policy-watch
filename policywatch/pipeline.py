"""High-level pipeline functions shared by the CLI and the dashboard.

These tie together the existing building blocks (sources, extractor, enricher, store, tracker)
so both interfaces call the same code paths:

  discover_candidates  -> find publications for a month
  enrich_to_pending    -> extract + enrich + write drafts to the store as 'pending'
  publish              -> mark published in the store AND append to the tracker copy
"""

from __future__ import annotations

from datetime import date
from typing import Callable, List, Optional

from .config import Config
from .enrich import Enricher
from .extract import Extractor
from .models import Publication, TrackerRow
from .sources import discover_month
from .store import Entry, Store
from .tracker import Tracker


def get_store(cfg: Config) -> Store:
    return Store(cfg.store_path)


def discover_candidates(cfg: Config, year: int, month: int) -> List[Publication]:
    return discover_month(cfg, year, month)


def build_publications_from_urls(urls: List[str]) -> List[Publication]:
    """Turn a list of URLs into Publications (source guessed from domain). This is the
    primary, human-curated input path - the AI does everything after this."""
    from .sources.manual import _org_from_url

    pubs: List[Publication] = []
    seen: set[str] = set()
    for u in urls:
        u = u.strip()
        if not u or u.startswith("#") or u in seen:
            continue
        seen.add(u)
        pubs.append(Publication(source_org=_org_from_url(u), title=u, url=u, always_include=True))
    return pubs


def ingest_urls(
    cfg: Config, urls: List[str], month_str: str,
    enricher: Optional[Enricher] = None, progress: Optional[Callable[[str], None]] = None,
) -> List[Entry]:
    """Human-curated path: fetch + enrich the given URLs straight into the pending queue."""
    pubs = build_publications_from_urls(urls)
    if not pubs:
        return []
    return enrich_to_pending(cfg, pubs, month_str, enricher=enricher, progress=progress)


def enrich_to_pending(
    cfg: Config,
    pubs: List[Publication],
    month_str: str,
    enricher: Optional[Enricher] = None,
    progress: Optional[Callable[[str], None]] = None,
) -> List[Entry]:
    """Extract + enrich each publication and add it to the store as pending."""
    enricher = enricher or Enricher(cfg)
    extractor = Extractor(cache_dir=cfg.cache_dir)
    store = get_store(cfg)

    entries: List[Entry] = []
    for pub in pubs:
        if progress:
            progress(f"{pub.source_org}: {pub.title[:70]}")
        extractor.populate(pub)
        enrichment, _warnings = enricher.enrich(pub)
        entries.append(Entry.from_pub_enrichment(pub, enrichment, month=month_str))

    store.add_pending(entries)
    return entries


def run_cycle(cfg: Config, year: int, month: int, month_str: str) -> int:
    """One automated sweep: discover, keep the likely-relevant items, enrich them into the
    pending queue. Idempotent (the store de-dupes by URL), so it is safe to run on a schedule.
    Returns the number of NEW pending entries added."""
    from .relevance import suggest_include

    pubs = discover_candidates(cfg, year, month)
    relevant = [p for p in pubs if suggest_include(p, cfg)]
    before = len(get_store(cfg).all())
    enrich_to_pending(cfg, relevant, month_str)
    after = len(get_store(cfg).all())
    return after - before


def publish(cfg: Config, entry_id: str, in_place: bool = False, approver: str = "") -> Optional[Entry]:
    """Mark an entry published and append it to the tracker (a copy by default)."""
    from .store import PUBLISHED

    store = get_store(cfg)
    entry = store.get(entry_id)
    if entry is None:
        return None
    if entry.status == PUBLISHED:
        return entry  # already published; do not append again

    month = int(entry.month.split("-")[1]) if entry.month else date.today().month
    if in_place:
        tracker = Tracker(cfg.tracker_source)
    else:
        tracker = Tracker.open_or_copy(cfg.tracker_source, cfg.output_dir)
    row = TrackerRow(publication=entry.to_publication(), enrichment=entry.to_enrichment())
    tracker.append_rows(month, [row], logged=date.today())
    # Refresh the Trend Tracker tab from all published entries plus this one.
    published = store.list(status=PUBLISHED) + [entry]
    tracker.update_trend_tracker(published)
    tracker.save()

    return store.approve(entry_id, approver=approver)


def reject(cfg: Config, entry_id: str) -> Optional[Entry]:
    return get_store(cfg).reject(entry_id)
