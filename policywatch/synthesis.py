"""Quarterly synthesis.

Produces a claim-led quarterly report from the PUBLISHED entries in the store: a concise
(under 2,500 words) regulatory story rather than a document-by-document summary - an executive
summary anchored on the quarter's defining developments, thematic sections that build a narrative
argument, and a forward-signals section. The references list (grouped by issuing body) is appended
deterministically in code after the model's narrative - so it costs no model tokens and can never
be truncated. When `config/q1_recap.md` is present its distilled previous-quarter themes are
injected so the report builds explicitly on the prior quarter.

Dry-run returns the deterministic skeleton (so the report structure is visible without a key);
with an API key, Claude writes the narrative. References are always assembled from the entries.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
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


def _public_url(raw: str | None) -> str:
    """Only cite real public links. Uploaded documents carry an internal 'upload://' pseudo-URL
    (see the ingest facade) which is not resolvable by a reader, so it must never be published."""
    if raw and (raw.startswith("http://") or raw.startswith("https://")):
        return raw
    return ""


def _references(entries: List[Entry]) -> str:
    by_source: dict[str, List[Entry]] = defaultdict(list)
    for e in entries:
        by_source[e.source_org or "Other"].append(e)
    lines = ["## References", ""]
    for source in sorted(by_source):
        lines.append(f"**{source}**")
        for e in by_source[source]:
            when = f" ({e.date_published})" if e.date_published else ""
            url = _public_url(e.url)
            link = f" - {url}" if url else ""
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
    # References are deterministic (title/date/URL per entry). Build them in code and append after
    # the narrative, rather than spending model tokens generating them (where they get truncated).
    references = _references(entries)
    client = build_client(cfg)
    if client.is_dry_run:
        return "> Draft generated in dry-run mode (no API key).\n\n" + skeleton + "\n\n" + references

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

    today = datetime.now(timezone.utc).date().isoformat()

    system = (
        "You are a regulatory-intelligence analyst writing FinTech West's quarterly report - the "
        "distributed analytical product for the South West UK FinTech community.\n\n"
        f"TODAY'S DATE IS {today}. Treat this as the moment of publication. Only a date falling "
        "after it may be presented as upcoming, immediate or urgent; a date that has already "
        "passed must be described as already in force, or as a reminder of an obligation that has "
        "bitten - never as a pending deadline. Check every date you frame as a deadline against "
        f"{today} before you write it.\n\n"
        "LEGAL STATUS: state precisely how far each measure has actually travelled, and never "
        "overstate it. Distinguish a consultation or proposal, from confirmed government policy or "
        "intention, from a Bill introduced to Parliament (name the Bill and the stage it has "
        "reached), from enacted legislation, from rules actually in force. A measure is only 'in "
        "statute', 'law' or 'delivered' once it has been enacted - an announced intention or a Bill "
        "in progress is not. Naming the instrument and its stage is stronger and more useful than a "
        "vague claim of finality.\n\n"
        "FIGURES: when you cite a breakdown, a total or a population, only name the categories that "
        "the figure actually covers; do not introduce groups the numbers do not account for, and do "
        "not let an example imply a number it is not part of.\n\n"
        "CONSISTENCY: the executive summary, the thematic body and the forward-looking section must "
        "agree with one another. Before finishing, re-read what you have written and check that no "
        "section contradicts another - in particular, anything you describe as still progressing "
        "through Parliament or still expected in a later period must not be described anywhere else "
        "as already done.\n\n"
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
        "drop a source as less significant, but do not give minor items standalone paragraphs. "
        "Where a press release or news story merely announces a publication already covered this "
        "quarter, fold it into that publication's thread rather than treating it as a separate "
        "development.\n\n"
        "SUBSTANCE: analyse what the publications mean for FinTech West firms (who is affected and "
        "why), and close with a forward view of the next 6-12 months for UK fintechs - near-term "
        "deadlines, live commercial opportunities (such as interim waivers or regulatory "
        "sandboxes), and shifting capital or innovation trends.\n\n"
        "STRUCTURE: (1) executive summary anchored on the 2-3 developments that define the "
        "quarter; (2) claim-led thematic sections (an argument, not a label); (3) a 'Forward "
        "signals and what to watch' section - this is the FINAL section you write. Do NOT write a "
        "references or sources section; a complete reference list is appended automatically after "
        "your text.\n\n"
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
    body = client.complete(system, user, max_tokens=6000)
    return f"{body.rstrip()}\n\n{references}"
