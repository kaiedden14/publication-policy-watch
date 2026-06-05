"""JSON-backed entry store with publish state.

The dashboard reads from here. Each `Entry` carries a status (pending/published/rejected) that
the Excel tracker cannot represent. Drafts arrive as *pending*; approval marks them *published*
(and the pipeline then appends them to the tracker). Entries are de-duplicated by URL.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from .models import Enrichment, Publication

PENDING = "pending"
PUBLISHED = "published"
REJECTED = "rejected"
STATUSES = (PENDING, PUBLISHED, REJECTED)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def make_id(key: str) -> str:
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]


@dataclass
class Entry:
    id: str
    status: str
    source_org: str
    title: str
    url: str
    pub_type: str
    date_published: str
    primary_theme: str
    sub_theme: str
    key_summary: str
    key_points: list = field(default_factory=list)
    affected_segments: list = field(default_factory=list)
    relevance_to_ftw: str = ""
    relevance_rating: str = ""
    trend_signal_flag: str = ""
    notes: str = ""
    month: str = ""          # YYYY-MM the entry is logged under
    discovered_at: str = ""
    published_at: str = ""
    approved_by: str = ""    # audit trail: who approved the publish

    @classmethod
    def from_pub_enrichment(cls, pub: Publication, enr: Enrichment, month: str = "") -> "Entry":
        return cls(
            id=make_id(pub.url or pub.title),
            status=PENDING,
            source_org=pub.source_org,
            title=pub.title,
            url=pub.url,
            pub_type=pub.pub_type or "Other",
            date_published=pub.date_published or "",
            primary_theme=enr.primary_theme,
            sub_theme=enr.sub_theme,
            key_summary=enr.key_summary,
            key_points=list(enr.key_points or []),
            affected_segments=list(enr.affected_segments or []),
            relevance_to_ftw=enr.relevance_to_ftw,
            relevance_rating=enr.relevance_rating,
            trend_signal_flag=enr.trend_signal_flag,
            notes=enr.notes,
            month=month,
            discovered_at=_now_iso(),
        )

    def to_publication(self) -> Publication:
        return Publication(
            source_org=self.source_org,
            title=self.title,
            url=self.url,
            pub_type=self.pub_type,
            date_published=self.date_published or None,
        )

    def to_enrichment(self) -> Enrichment:
        return Enrichment(
            primary_theme=self.primary_theme,
            sub_theme=self.sub_theme,
            key_summary=self.key_summary,
            relevance_to_ftw=self.relevance_to_ftw,
            relevance_rating=self.relevance_rating,
            trend_signal_flag=self.trend_signal_flag,
            key_points=list(self.key_points or []),
            affected_segments=list(self.affected_segments or []),
            notes=self.notes,
        )


class Store:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._entries: List[Entry] = self._load()

    def _load(self) -> List[Entry]:
        if not self.path.exists():
            return []
        data = json.loads(self.path.read_text(encoding="utf-8"))
        return [Entry(**d) for d in data]

    def _save(self) -> None:
        # Atomic write: serialise to a temp file then replace, so an interrupted run
        # cannot leave a half-written (corrupt) store.json.
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(
            json.dumps([asdict(e) for e in self._entries], indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        os.replace(tmp, self.path)

    # --- writes -----------------------------------------------------------
    def add_pending(self, entries: List[Entry]) -> int:
        """Add entries as pending, skipping any whose id already exists. Returns count added."""
        existing = {e.id for e in self._entries}
        added = 0
        for e in entries:
            if e.id in existing:
                continue
            e.status = PENDING
            self._entries.append(e)
            existing.add(e.id)
            added += 1
        self._save()
        return added

    def set_status(self, entry_id: str, status: str, approver: str = "") -> Optional[Entry]:
        if status not in STATUSES:
            raise ValueError(f"invalid status: {status}")
        entry = self.get(entry_id)
        if entry is None:
            return None
        entry.status = status
        if status == PUBLISHED:
            entry.published_at = _now_iso()
            entry.approved_by = approver or "unknown"
        else:
            entry.published_at = ""
        self._save()
        return entry

    def approve(self, entry_id: str, approver: str = "") -> Optional[Entry]:
        return self.set_status(entry_id, PUBLISHED, approver=approver)

    def reject(self, entry_id: str) -> Optional[Entry]:
        return self.set_status(entry_id, REJECTED)

    def update_fields(self, entry_id: str, **fields) -> Optional[Entry]:
        """Edit entry fields (used by the dashboard review screen)."""
        entry = self.get(entry_id)
        if entry is None:
            return None
        for k, v in fields.items():
            if hasattr(entry, k):
                setattr(entry, k, v)
        self._save()
        return entry

    # --- reads ------------------------------------------------------------
    def get(self, entry_id: str) -> Optional[Entry]:
        return next((e for e in self._entries if e.id == entry_id), None)

    def all(self) -> List[Entry]:
        return list(self._entries)

    def list(self, status: Optional[str] = None, **filters) -> List[Entry]:
        out = self._entries
        if status:
            out = [e for e in out if e.status == status]
        for key, value in filters.items():
            if value:
                out = [e for e in out if getattr(e, key, None) == value]
        # Newest first by publication date then discovery time.
        return sorted(out, key=lambda e: (e.date_published, e.discovered_at), reverse=True)
