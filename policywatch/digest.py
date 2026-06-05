"""Segment digest / newsletter - the push counterpart to the dashboard feed.

Builds a per-segment digest of recently published, relevant items: "here is what affects
*your* kind of firm." This is the content of the alert/newsletter. Sending is optional and
env-gated (SMTP_*), so the prototype runs with no email infrastructure - you preview/download
the digest, and wire up sending later.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import List

from .config import Config
from .store import PUBLISHED, Entry, Store

RATING_ORDER = {"Low": 0, "Medium": 1, "High": 2}
ALL_SEGMENTS = "All segments"


def _published_dt(entry: Entry) -> datetime | None:
    ts = entry.published_at or entry.discovered_at
    if not ts:
        return None
    try:
        dt = datetime.fromisoformat(ts)
    except ValueError:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


def entries_for_segment(
    store: Store, segment: str, since_days: int = 30, min_rating: str = "Medium"
) -> List[Entry]:
    """Published items affecting `segment` (plus cross-sector), at/above min_rating, recent."""
    floor = RATING_ORDER.get(min_rating, 0)
    cutoff = datetime.now(timezone.utc) - timedelta(days=since_days)
    out: List[Entry] = []
    for e in store.list(status=PUBLISHED):
        seg = e.affected_segments or []
        if segment != ALL_SEGMENTS and not (segment in seg or "Cross-sector" in seg or not seg):
            continue
        if RATING_ORDER.get(e.relevance_rating, 0) < floor:
            continue
        dt = _published_dt(e)
        if dt is not None and dt < cutoff:
            continue
        out.append(e)
    # Highest relevance first; store.list already ordered newest-first within that.
    out.sort(key=lambda e: RATING_ORDER.get(e.relevance_rating, 0), reverse=True)
    return out


def build_segment_digest(
    cfg: Config, segment: str, since_days: int = 30, min_rating: str = "Medium"
) -> str:
    """Markdown digest for one segment - ready to send or publish."""
    store = Store(cfg.store_path)
    items = entries_for_segment(store, segment, since_days, min_rating)
    title = f"FinTech West Policy Watch - {segment} update"
    if not items:
        return (f"# {title}\n\nNo new {min_rating}+ relevance items affecting {segment} "
                f"in the last {since_days} days.")

    lines = [f"# {title}", "",
             f"The {len(items)} most relevant regulatory update(s) for {segment} firms "
             f"in the last {since_days} days:", ""]
    for e in items:
        lines.append(f"## {e.title}")
        lines.append(f"*{e.source_org} · {e.date_published or ''} · {e.relevance_rating} relevance*")
        lines.append("")
        for p in (e.key_points or [e.key_summary]):
            lines.append(f"- {p}")
        if e.relevance_to_ftw:
            lines += ["", f"**What it means for you:** {e.relevance_to_ftw}"]
        if e.trend_signal_flag:
            lines.append(f"**Watch:** {e.trend_signal_flag}")
        if e.url:
            lines.append(f"[Read the source]({e.url})")
        lines.append("")
    return "\n".join(lines).strip()


def send_digest_smtp(subject: str, body_markdown: str, recipients: list[str]) -> None:
    """OPTIONAL email send via SMTP_* env vars. Not used by default; call only when you've
    set SMTP_HOST/SMTP_PORT/SMTP_USER/SMTP_PASSWORD/SMTP_FROM. Sends plain text."""
    import os
    import smtplib
    from email.mime.text import MIMEText

    host = os.environ.get("SMTP_HOST")
    if not host:
        raise RuntimeError("SMTP not configured (set SMTP_HOST, SMTP_PORT, SMTP_USER, "
                           "SMTP_PASSWORD, SMTP_FROM).")
    msg = MIMEText(body_markdown)
    msg["Subject"] = subject
    msg["From"] = os.environ.get("SMTP_FROM", os.environ["SMTP_USER"])
    msg["To"] = ", ".join(recipients)
    with smtplib.SMTP(host, int(os.environ.get("SMTP_PORT", 587))) as s:
        s.starttls()
        s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        s.send_message(msg)
