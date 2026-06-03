"""Fetch a publication URL and extract readable text.

Handles HTML (BeautifulSoup) and PDF (pypdf). Extracted text is capped to keep the
enrichment prompt within a sensible token/cost budget. Fetched bytes are cached on disk so
repeated runs (and the review->enrich cycle) do not re-download.
"""

from __future__ import annotations

import hashlib
import io
from pathlib import Path
from typing import Optional

import requests
from bs4 import BeautifulSoup

from .models import Publication

# ~60k chars is roughly 15k tokens - enough for analysis, bounded for cost.
MAX_CHARS = 60_000
_HEADERS = {"User-Agent": "policywatch/0.1 (+FinTechWest)"}


class Extractor:
    def __init__(self, cache_dir: Optional[Path] = None):
        self.cache_dir = cache_dir
        if cache_dir:
            cache_dir.mkdir(parents=True, exist_ok=True)
        self.session = requests.Session()
        self.session.headers.update(_HEADERS)

    def populate(self, pub: Publication) -> Publication:
        """Fetch and attach raw_text (and a real title for manual entries) in place."""
        try:
            content, content_type = self._fetch(pub.url)
        except requests.RequestException as exc:
            print(f"  [extract] warning: could not fetch {pub.url}: {exc}")
            pub.raw_text = ""
            return pub

        if self._is_pdf(pub.url, content_type):
            pub.raw_text = self._pdf_text(content)
        else:
            text, title = self._html_text(content)
            pub.raw_text = text
            # If the title is just the URL (manual entry), use the page title.
            if title and (not pub.title or pub.title == pub.url):
                pub.title = title
        return pub

    # --- fetching ---------------------------------------------------------
    def _fetch(self, url: str) -> tuple[bytes, str]:
        cache_file = self._cache_path(url)
        if cache_file and cache_file.exists():
            return cache_file.read_bytes(), self._guess_type(url)
        resp = self.session.get(url, timeout=45)
        resp.raise_for_status()
        if cache_file:
            cache_file.write_bytes(resp.content)
        return resp.content, resp.headers.get("Content-Type", "")

    def _cache_path(self, url: str) -> Optional[Path]:
        if not self.cache_dir:
            return None
        h = hashlib.sha256(url.encode()).hexdigest()[:16]
        return self.cache_dir / f"{h}.bin"

    # --- type detection ---------------------------------------------------
    @staticmethod
    def _is_pdf(url: str, content_type: str) -> bool:
        return url.lower().endswith(".pdf") or "application/pdf" in content_type.lower()

    @staticmethod
    def _guess_type(url: str) -> str:
        return "application/pdf" if url.lower().endswith(".pdf") else "text/html"

    # --- extraction -------------------------------------------------------
    @staticmethod
    def _pdf_text(content: bytes) -> str:
        from pypdf import PdfReader

        try:
            reader = PdfReader(io.BytesIO(content))
            parts = [page.extract_text() or "" for page in reader.pages]
            return "\n".join(parts)[:MAX_CHARS]
        except Exception as exc:
            print(f"  [extract] warning: PDF parse failed: {exc}")
            return ""

    @staticmethod
    def _html_text(content: bytes) -> tuple[str, Optional[str]]:
        soup = BeautifulSoup(content, "html.parser")
        for tag in soup(["script", "style", "nav", "header", "footer", "aside"]):
            tag.decompose()
        title = soup.title.get_text(strip=True) if soup.title else None
        # Prefer the main content region when present.
        main = soup.find("main") or soup.find("article") or soup.body or soup
        text = main.get_text(separator="\n", strip=True)
        # Collapse blank lines.
        text = "\n".join(line for line in text.splitlines() if line.strip())
        return text[:MAX_CHARS], title
