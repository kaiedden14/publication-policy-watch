"""Quarterly synthesis.

Produces a claim-led quarterly report from the PUBLISHED entries in the store: a concise
(under 2,500 words) regulatory story rather than a document-by-document summary - an executive
summary anchored on the quarter's defining developments, thematic sections that build a narrative
argument, and a forward-signals section. Sources are hyperlinked inline where they are discussed
(no standalone references section). When `config/q1_recap.md` is present its distilled
previous-quarter themes are injected so the report builds explicitly on the prior quarter.

Dry-run returns the deterministic skeleton (so the report structure is visible without a key);
with an API key, Claude writes the narrative. References are always assembled from the entries.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import List

from .config import REPO_ROOT, Config
from .enrich import build_client
from .store import PUBLISHED, Entry, Store

QUARTER_MONTHS = {1: (1, 2, 3), 2: (4, 5, 6), 3: (7, 8, 9), 4: (10, 11, 12)}


def _read_optional(path: Path) -> str:
    """Read a config file if it exists; empty string otherwise (continuity is optional)."""
    return path.read_text(encoding="utf-8").strip() if path.exists() else ""


def _quarter_entries(store: Store, year: int, quarter: int) -> List[Entry]:
    months = {f"{year:04d}-{m:02d}" for m in QUARTER_MONTHS[quarter]}
    return [e for e in store.list(status=PUBLISHED) if e.month in months]


def _source_links(entries: List[Entry]) -> str:
    """A title -> URL map handed to the model so it can hyperlink each source inline in the body
    (rather than emitting a standalone references section). Not meant to be reproduced verbatim."""
    lines = ["## Source links (hyperlink these inline in the body; do NOT reproduce as a section)", ""]
    for e in entries:
        if not e.url:
            continue
        org = f" [{e.source_org}]" if e.source_org else ""
        when = f" ({e.date_published})" if e.date_published else ""
        lines.append(f'- "{e.title}"{org}{when}: {e.url}')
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

    lines.append(_source_links(entries))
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

    # Optional previous-quarter continuity: a distilled recap of the prior report's themes so the
    # narrative builds forward rather than starting cold. Absent file -> no continuity block.
    recap = _read_optional(REPO_ROOT / "config" / "q1_recap.md")
    continuity = (
        "Build on the previous quarter: where this quarter's developments advance, complete, or "
        "reverse the threads in the previous-quarter recap provided, make that continuity "
        "explicit. "
        if recap
        else ""
    )

    system = (
        "You are a regulatory-intelligence analyst writing FinTech West's quarterly report - the "
        "distributed analytical product for the South West UK FinTech community.\n\n"
        "LENGTH: the finished report must be under 2,500 words - a strict cap, not a target. Be "
        "economical and high-signal; cut filler. If you are running long, tighten earlier sections "
        "rather than dropping later ones - the forward-looking closing section must always be "
        "completed. Prefer a few tight, well-argued sections over many thin ones; verify every "
        "section you name in the executive summary is fully drafted before you end.\n\n"
        "APPROACH: synthesise the publications into a single regulatory story, not a document-by-"
        "document summary. Build claim-led thematic threads that integrate the perspectives of "
        "different authorities (e.g. the Financial Conduct Authority, the Bank of England and "
        "HM Treasury) into cohesive narratives; distinguish explicit links (documents naming the "
        "same thing) from synthesised links (visible only across documents). "
        + continuity
        + "Incorporate insight from every source provided: give the defining developments depth, "
        "and fold smaller or related sources into grouped sentences so each is represented - never "
        "drop a source as less significant, but do not give minor items standalone paragraphs.\n\n"
        "SUBSTANCE: analyse what the publications mean for FinTech West firms (who is affected and "
        "why), and close with a forward view of the next 6-12 months for UK fintechs - near-term "
        "deadlines, live commercial opportunities (such as interim waivers or regulatory "
        "sandboxes), and shifting capital or innovation trends.\n\n"
        "STRUCTURE: (1) executive summary anchored on the 2-3 developments that define the "
        "quarter; (2) claim-led thematic sections (an argument, not a label); (3) a 'Forward "
        "signals and what to watch' section. Do NOT add a references or sources section.\n\n"
        "LINKS: instead of a references section, hyperlink each source inline the first time you "
        "discuss it in the body, using markdown [name](url) with the URL from the 'Source links' "
        "list, e.g. [Regulatory Priorities: Payments](https://www.fca.org.uk/...). Every source in "
        "that list must be mentioned and linked at least once, at the point where it is analysed.\n\n"
        "STYLE: be claim-led and neutral toward regulators; use hyphens not em dashes; expand "
        "every abbreviation on first use - organisations and technical or regime terms alike, e.g. "
        "'Qualifying Cryptoasset Trading Platform (QCATP)' - then use the abbreviation only. Ground "
        "every claim in the supplied material. Output markdown."
    )

    recap_block = (
        f"\n\n## Previous quarter recap - build the story forward from these threads\n\n{recap}\n"
        if recap
        else ""
    )
    user = (
        f"Draft the Q{quarter} {year} report from the following published items."
        f"{recap_block}\n\n{skeleton}"
    )
    # Headroom above the ~2,500-word (~3,500-token) target so the report never truncates before the
    # closing section; length is governed by the prompt's hard word cap, not this ceiling.
    return client.complete(system, user, max_tokens=6000)
