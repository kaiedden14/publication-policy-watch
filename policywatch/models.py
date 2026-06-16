"""Core data models for the pipeline.

A `Publication` is what discovery + extraction produce (metadata + source text).
An `Enrichment` is what the LLM produces (the analytical fields a human used to write).
A `TrackerRow` combines both plus bookkeeping, and maps 1:1 to the 15-column tracker schema.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

# The tracker's 15 columns, in order. Used by the tracker writer to keep schema fidelity.
TRACKER_COLUMNS = [
    "Entry #",
    "Date Published",
    "Date Logged",
    "Source Organisation",
    "Publication Title",
    "Publication Type",
    "URL / Link to Source",
    "Primary Theme",
    "Sub-Theme / Topic Tag",
    "Key Summary",
    "Relevance to FinTech West",
    "Relevance Rating",
    "Trend / Signal Flag",
    "Used in Report?",
    "Notes / Follow-Up Actions",
]


@dataclass
class Publication:
    """A candidate publication discovered from a source (before enrichment)."""

    source_org: str
    title: str
    url: str
    pub_type: Optional[str] = None
    date_published: Optional[str] = None  # ISO date string where known
    raw_text: Optional[str] = None        # populated by the extractor
    always_include: bool = False          # manual/curated items: pre-tick in review

    @property
    def has_text(self) -> bool:
        return bool(self.raw_text and self.raw_text.strip())


@dataclass
class Enrichment:
    """The analytical fields produced by the enricher (LLM or dry-run stub)."""

    primary_theme: str
    sub_theme: str
    key_summary: str          # one-line headline of what it means
    relevance_to_ftw: str
    relevance_rating: str
    trend_signal_flag: str
    key_points: list = field(default_factory=list)        # ~5 bullet points
    affected_segments: list = field(default_factory=list)  # firm-type segments it affects
    title: str = ""           # the official publication title (cleans up PDF/HTML extraction)
    notes: str = ""


# Fields that must never be blank when logging (honours the tracker's "no blank fields" rule).
REQUIRED_ENRICHMENT_FIELDS = (
    "primary_theme",
    "sub_theme",
    "key_summary",
    "relevance_to_ftw",
    "relevance_rating",
    "trend_signal_flag",
)


@dataclass
class TrackerRow:
    """A full tracker row: publication + enrichment + bookkeeping."""

    publication: Publication
    enrichment: Enrichment
    entry_number: Optional[int] = None
    date_logged: Optional[str] = None
    used_in_report: str = "No"

    def to_cells(self) -> list:
        """Render to a list of 15 cell values in TRACKER_COLUMNS order."""
        p, e = self.publication, self.enrichment
        return [
            self.entry_number,
            p.date_published or "",
            self.date_logged or "",
            p.source_org,
            p.title,
            p.pub_type or "Other",
            p.url,
            e.primary_theme,
            e.sub_theme,
            self._summary_cell(),
            e.relevance_to_ftw,
            e.relevance_rating,
            e.trend_signal_flag,
            self.used_in_report,
            e.notes,
        ]

    def _summary_cell(self) -> str:
        """Key Summary cell = headline followed by the key points, matching tracker style."""
        e = self.enrichment
        parts = [e.key_summary.strip()] if e.key_summary else []
        parts += [f"- {p.strip()}" for p in (e.key_points or []) if str(p).strip()]
        return "\n".join(parts)
