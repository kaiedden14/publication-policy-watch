"""Monthly working-brief generator.

Produces the internal monthly brief from a month's PUBLISHED entries - descriptive, faithful
to sources, organised around thematic threads (not a chronological list), per the FinTech West
brief. Dry-run returns the deterministic structured draft; with an API key, Claude turns it
into connected prose. Mirrors the structure of the April 2026 working brief.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
from typing import List

from .config import Config
from .enrich import build_client
from .store import PUBLISHED, Entry, Store


def month_entries(store: Store, year: int, month: int) -> List[Entry]:
    key = f"{year:04d}-{month:02d}"
    return [e for e in store.list(status=PUBLISHED) if e.month == key]


def _structured_brief(entries: List[Entry], year: int, month: int) -> str:
    month_name = date(year, month, 1).strftime("%B")
    by_theme: dict[str, List[Entry]] = defaultdict(list)
    for e in entries:
        by_theme[e.sub_theme or "Other"].append(e)
    src = Counter(e.source_org for e in entries)
    src_str = ", ".join(f"{n} from {s}" for s, n in src.most_common())

    lines = [f"# Publication & Policy Watch: {month_name} {year}", ""]
    lines += ["## " + f"{month_name} in brief", ""]
    lines += [
        f"{month_name} logged {len(entries)} relevant publication(s) ({src_str}). "
        "The material is organised below around thematic threads.",
        "",
    ]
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
    return "\n".join(lines).strip()


def generate_month_brief(cfg: Config, year: int, month: int) -> str:
    store = Store(cfg.store_path)
    entries = month_entries(store, year, month)
    month_name = date(year, month, 1).strftime("%B")
    if not entries:
        return (
            f"# {month_name} {year}\n\nNo published items yet for this month. "
            "Approve entries in the admin page to build the monthly brief."
        )

    structured = _structured_brief(entries, year, month)
    client = build_client(cfg)
    if client.is_dry_run:
        return "> Draft generated in dry-run mode (no API key).\n\n" + structured

    system = (
        "You are writing FinTech West's internal MONTHLY working brief. It is descriptive and "
        "faithful to sources, organised around thematic threads rather than a chronological "
        "list. Make the bundling of related items explicit, note connections to prior threads, "
        "flag notable absences and forward signals. Neutral toward regulators. Use hyphens not "
        "em dashes; give each body's full name with its abbreviation on first mention, then the "
        "abbreviation only. Output markdown."
    )
    user = f"Draft the {month_name} {year} working brief from these published items:\n\n{structured}"
    return client.complete(system, user, max_tokens=3000)
