"""Quarterly synthesis.

Produces a thematic markdown draft of a quarter from the PUBLISHED entries in the store,
grouped by sub-theme. In dry-run mode it returns the deterministic structured draft (clearly
labelled). With an API key it asks Claude to weave that material into a claim-led narrative in
the style of the Q1 2026 benchmark report. The full benchmarked synthesiser is Phase 2.
"""

from __future__ import annotations

from collections import defaultdict
from typing import List

from .config import Config
from .enrich import build_client
from .store import PUBLISHED, Entry, Store

QUARTER_MONTHS = {1: (1, 2, 3), 2: (4, 5, 6), 3: (7, 8, 9), 4: (10, 11, 12)}


def _quarter_entries(store: Store, year: int, quarter: int) -> List[Entry]:
    months = {f"{year:04d}-{m:02d}" for m in QUARTER_MONTHS[quarter]}
    return [e for e in store.list(status=PUBLISHED) if e.month in months]


def _structured_draft(entries: List[Entry], year: int, quarter: int) -> str:
    by_theme: dict[str, List[Entry]] = defaultdict(list)
    for e in entries:
        by_theme[e.sub_theme or "Other"].append(e)

    lines = [f"# Q{quarter} {year} - FinTech West Policy & Regulation Watch", ""]
    lines.append(
        f"This quarter covers {len(entries)} published item(s) across "
        f"{len(by_theme)} theme(s). The material is organised thematically below."
    )
    lines.append("")
    for theme in sorted(by_theme):
        items = by_theme[theme]
        lines.append(f"## {theme}")
        lines.append("")
        for e in items:
            date = e.date_published or "date unknown"
            lines.append(f"### {e.title}")
            lines.append(f"*{e.source_org} - {date}*")
            lines.append("")
            for p in (e.key_points or [e.key_summary]):
                lines.append(f"- {p}")
            if e.relevance_to_ftw:
                lines.append("")
                lines.append(f"**Relevance to FinTech West:** {e.relevance_to_ftw}")
            lines.append("")
    return "\n".join(lines).strip()


def synthesise_quarter(cfg: Config, year: int, quarter: int) -> str:
    if quarter not in QUARTER_MONTHS:
        raise ValueError("quarter must be 1-4")
    store = Store(cfg.store_path)
    entries = _quarter_entries(store, year, quarter)
    if not entries:
        return (
            f"# Q{quarter} {year}\n\nNo published items yet for this quarter. "
            "Approve entries in the admin page to build the quarterly report."
        )

    structured = _structured_draft(entries, year, quarter)
    client = build_client(cfg)
    if client.is_dry_run:
        return "> Draft generated in dry-run mode (no API key).\n\n" + structured

    system = (
        "You are a regulatory-intelligence analyst for FinTech West. Write a claim-led, "
        "thematic quarterly report that weaves the supplied published items into a single "
        "narrative argument, neutral toward regulators. Use hyphens not em dashes; give each "
        "body's full name with its abbreviation on first mention, then the abbreviation only. "
        "Build toward clear takeaways. Output markdown."
    )
    user = (
        f"Draft the Q{quarter} {year} report from the following published items.\n\n{structured}"
    )
    return client.complete(system, user, max_tokens=4000)
