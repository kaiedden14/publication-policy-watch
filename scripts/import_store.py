"""Import the legacy JSON store (output/store.json) into the API database (idempotent).

Maps the store's field names to the DB/API names:
  relevance_to_ftw  -> meaning
  relevance_rating  -> priority
  trend_signal_flag -> signal
Preserves entry ids, status, approver, and timestamps. Safe to run repeatedly (upsert by id).

Usage:  python scripts/import_store.py [path/to/store.json]
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

# Make 'backend' and 'policywatch' importable when run from the repo root.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.app.db import get_engine, init_db  # noqa: E402
from backend.app.models import Document, quarter_of  # noqa: E402
from policywatch.config import load_config  # noqa: E402
from sqlmodel import Session, select  # noqa: E402


def _dt(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def main(path: str | None = None) -> int:
    store_path = Path(path) if path else load_config().store_path
    if not store_path.exists():
        print(f"No store found at {store_path} - nothing to import.")
        return 0

    import json
    entries = json.loads(store_path.read_text(encoding="utf-8"))
    init_db()

    added, updated = 0, 0
    with Session(get_engine()) as session:
        for e in entries:
            month = e.get("month", "")
            fields = dict(
                url=e.get("url", ""),
                title=e.get("title", ""),
                source_org=e.get("source_org", ""),
                pub_type=e.get("pub_type", "") or "Other",
                date_published=e.get("date_published", ""),
                month=month,
                quarter=quarter_of(month),
                primary_theme=e.get("primary_theme", ""),
                sub_theme=e.get("sub_theme", ""),
                key_summary=e.get("key_summary", ""),
                key_points=list(e.get("key_points") or []),
                affected_segments=list(e.get("affected_segments") or []),
                meaning=e.get("relevance_to_ftw", ""),
                priority=e.get("relevance_rating", "") or "Medium",
                signal=e.get("trend_signal_flag", ""),
                notes=e.get("notes", ""),
                status=e.get("status", "pending"),
                approved_by=e.get("approved_by", ""),
            )
            existing = session.get(Document, e.get("id"))
            if existing:
                for k, v in fields.items():
                    setattr(existing, k, v)
                session.add(existing)
                updated += 1
            else:
                doc = Document(id=e.get("id"), **fields)
                if _dt(e.get("discovered_at")):
                    doc.created_at = _dt(e.get("discovered_at"))
                doc.published_at = _dt(e.get("published_at"))
                session.add(doc)
                added += 1
        session.commit()

    print(f"Imported from {store_path}: {added} added, {updated} updated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else None))
