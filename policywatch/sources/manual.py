"""Manual URL connector.

For publications the automated feeds miss, list their URLs (one per line) in the file named
in config (config/manual_urls.txt). Lines starting with '#' are ignored. Metadata is minimal
here - the extractor fetches the page and the enricher infers type/theme from the text.
The source organisation is guessed from the domain.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Iterable
from urllib.parse import urlparse

from ..models import Publication
from .base import Source

DOMAIN_ORG = {
    "fca.org.uk": "FCA",
    "gov.uk": "HM Treasury",
    "bankofengland.co.uk": "Bank of England",
    "psr.org.uk": "PSR",
    "openbanking.org.uk": "Industry Body",
}


def _org_from_url(url: str) -> str:
    host = urlparse(url).netloc.lower().removeprefix("www.")
    for domain, org in DOMAIN_ORG.items():
        if host.endswith(domain):
            return org
    return "Other"


class ManualSource(Source):
    name = "manual"

    def __init__(self, cfg: dict, repo_root: Path):
        raw = cfg.get("urls_file")
        self.urls_file = (repo_root / raw) if raw and not Path(raw).is_absolute() else (
            Path(raw) if raw else None
        )
        # Per-month files live alongside the global one, e.g. config/manual_urls_2026-04.txt.
        self.config_dir = self.urls_file.parent if self.urls_file else (repo_root / "config")

    def discover(self, start: date, end: date) -> Iterable[Publication]:
        # The global list (persistent) plus an optional month-scoped list for back-fill.
        files = []
        if self.urls_file and self.urls_file.exists():
            files.append(self.urls_file)
        month_file = self.config_dir / f"manual_urls_{start:%Y-%m}.txt"
        if month_file.exists():
            files.append(month_file)

        seen = set()
        for fpath in files:
            for line in fpath.read_text(encoding="utf-8").splitlines():
                url = line.strip()
                if not url or url.startswith("#") or url in seen:
                    continue
                seen.add(url)
                yield Publication(
                    source_org=_org_from_url(url),
                    title=url,  # replaced with the real title after extraction
                    url=url,
                    pub_type=None,
                    date_published=None,
                    always_include=True,  # curated by hand -> pre-ticked in review
                )
