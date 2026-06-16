"""Quarterly synthesis.

Produces a claim-led quarterly report from the PUBLISHED entries in the store, benchmarked to
the structure of the Q1 2026 FinTech West report: an executive summary anchored on the quarter's
defining developments, thematic sections that build a narrative argument, a forward-signals
section, and references grouped by issuing body.

Dry-run returns the deterministic skeleton (so the report structure is visible without a key);
with an API key, Claude writes the narrative. References are always assembled from the entries.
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


def _references(entries: List[Entry]) -> str:
    by_source: dict[str, List[Entry]] = defaultdict(list)
    for e in entries:
        by_source[e.source_org or "Other"].append(e)
    lines = ["## References", ""]
    for source in sorted(by_source):
        lines.append(f"**{source}**")
        for e in by_source[source]:
            when = f" ({e.date_published})" if e.date_published else ""
            link = f" - {e.url}" if e.url else ""
            lines.append(f"- {e.title}{when}{link}")
        lines.append("")
    return "\n".join(lines).strip()


def _skeleton(entries: List[Entry], year: int, quarter: int) -> str:
    by_theme: dict[str, List[Entry]] = defaultdict(list)
    for e in entries:
        by_theme[e.sub_theme or "Other"].append(e)
    high = [e for e in entries if e.relevance_rating == "High"]

    lines = [f"# Q{quarter} {year} - UK FinTech Policy and Regulation Watch", ""]
    lines += ["## Executive summary", ""]
    lines += [
        f"This quarter covers {len(entries)} published item(s) across {len(by_theme)} theme(s), "
        f"of which {len(high)} are rated high relevance. The thematic threads below build toward "
        "the quarter's key takeaways.",
        "",
    ]
    if high:
        lines.append("Defining developments:")
        for e in high:
            lines.append(f"- {e.title} ({e.source_org}) - {e.key_summary}")
        lines.append("")

    for theme in sorted(by_theme):
        lines += [f"## {theme}", ""]
        for e in by_theme[theme]:
            when = e.date_published or "date unknown"
            lines.append(f"**{e.title}** ({e.source_org}, {when}). {e.key_summary}")
            for p in (e.key_points or []):
                lines.append(f"- {p}")
            if e.relevance_to_ftw:
                lines.append(f"*Relevance to FinTech West:* {e.relevance_to_ftw}")
            lines.append("")

    signals = [e for e in entries if e.trend_signal_flag]
    if signals:
        lines += ["## Forward signals and what to watch", ""]
        for e in signals:
            lines.append(f"- **{e.title}**: {e.trend_signal_flag}")
        lines.append("")

    lines.append(_references(entries))
    return "\n".join(lines).strip()


def synthesise_quarter(cfg: Config, year: int, quarter: int) -> str:
    if quarter not in QUARTER_MONTHS:
        raise ValueError("quarter must be 1-4")
    store = Store(cfg.store_path)
    entries = _quarter_entries(store, year, quarter)
    return synthesise_from_entries(cfg, entries, year, quarter)


def synthesise_from_entries(cfg: Config, entries: List[Entry], year: int, quarter: int) -> str:
    """Same synthesis with caller-supplied entries (e.g. from a database). Logic unchanged."""
    if not entries:
        return (
            f"# Q{quarter} {year}\n\nNo published items yet for this quarter. "
            "Approve entries in the admin page to build the quarterly report."
        )

    skeleton = _skeleton(entries, year, quarter)
    client = build_client(cfg)
    if client.is_dry_run:
        return "> Draft generated in dry-run mode (no API key).\n\n" + skeleton

    system = (
        "You are a regulatory-intelligence analyst writing FinTech West's quarterly report - the "
        "distributed analytical product. Follow this structure, benchmarked to the Q1 2026 "
        "report:\n"
        "1. Executive summary - anchor on the 2-3 developments that define the quarter and the "
        "practical implications for the FinTech West community.\n"
        "2. Thematic sections with claim-led headings (an argument, not a label) that weave the "
        "items into a single narrative; distinguish explicit links (documents naming the same "
        "thing) from synthesised links (visible only across documents).\n"
        "3. A 'Forward signals and what to watch' section.\n"
        "4. A references section grouped by issuing body (keep the one provided).\n\n"
        "Be claim-led and neutral toward regulators. Use hyphens not em dashes; give each body's "
        "full name with its abbreviation on first mention, then the abbreviation only. Ground "
        "every claim in the supplied material. Output markdown."
    )
    user = f"Draft the Q{quarter} {year} report from the following published items.\n\n{skeleton}"
    return client.complete(system, user, max_tokens=4000)
