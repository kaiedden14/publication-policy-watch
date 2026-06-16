"""Validation that turns a raw enrichment dict into a clean `Enrichment`.

Enforces the controlled vocabulary and the "no blank required fields" rule. Invalid
categorical values are coerced to the nearest allowed value (case-insensitive) where possible;
genuinely missing required fields raise, so nothing half-formed reaches the tracker.
"""

from __future__ import annotations

from typing import Tuple

from ..config import Config
from ..models import Enrichment, REQUIRED_ENRICHMENT_FIELDS


class EnrichmentValidationError(ValueError):
    pass


def _clean_points(value) -> list[str]:
    """Normalise key_points into a clean list of non-empty strings."""
    if isinstance(value, str):
        items = [p for p in value.replace(";", "\n").splitlines()]
    elif isinstance(value, (list, tuple)):
        items = list(value)
    else:
        items = []
    return [str(p).strip().lstrip("-• ").strip() for p in items if str(p).strip()]


def _coerce_choice(value: str, allowed: list[str], default: str) -> Tuple[str, bool]:
    """Return (chosen, was_coerced). Case-insensitive match, else default."""
    v = (value or "").strip()
    for a in allowed:
        if v.lower() == a.lower():
            return a, False
    return default, True


def validate(raw: dict, cfg: Config) -> Tuple[Enrichment, list[str]]:
    """Validate a raw dict from the LLM. Returns (Enrichment, warnings)."""
    warnings: list[str] = []
    vocab = cfg.vocab

    # Required free-text fields must be present and non-blank.
    for f in ("key_summary", "relevance_to_ftw", "trend_signal_flag"):
        if not str(raw.get(f, "")).strip():
            raise EnrichmentValidationError(f"missing required field: {f}")

    primary = cfg.normalise_primary_theme(str(raw.get("primary_theme", "")))
    primary, c = _coerce_choice(primary, vocab["primary_themes"], vocab["primary_themes"][0])
    if c:
        warnings.append(f"primary_theme coerced to '{primary}'")

    sub, c = _coerce_choice(str(raw.get("sub_theme", "")), vocab["sub_themes"], "Other")
    if c:
        warnings.append(f"sub_theme coerced to '{sub}'")

    rating, c = _coerce_choice(
        str(raw.get("relevance_rating", "")), vocab["relevance_ratings"], "Medium"
    )
    if c:
        warnings.append(f"relevance_rating coerced to '{rating}'")

    # key_points: accept a list, or a newline/semicolon-delimited string. Never blank -
    # fall back to the headline so the dashboard always has at least one point.
    key_points = _clean_points(raw.get("key_points"))
    if not key_points:
        key_points = [str(raw["key_summary"]).strip()]
        warnings.append("key_points missing; derived a single point from key_summary")

    # affected_segments: clean against the segment vocab; default to Cross-sector.
    segments_vocab = vocab.get("segments", [])
    raw_segments = _clean_points(raw.get("affected_segments"))
    affected_segments: list[str] = []
    for s in raw_segments:
        chosen, _ = _coerce_choice(s, segments_vocab, "Cross-sector") if segments_vocab else (s, False)
        if chosen not in affected_segments:
            affected_segments.append(chosen)
    if not affected_segments:
        affected_segments = ["Cross-sector"]

    enrichment = Enrichment(
        primary_theme=primary,
        sub_theme=sub,
        key_summary=str(raw["key_summary"]).strip(),
        relevance_to_ftw=str(raw["relevance_to_ftw"]).strip(),
        relevance_rating=rating,
        trend_signal_flag=str(raw["trend_signal_flag"]).strip(),
        key_points=key_points,
        affected_segments=affected_segments,
        title=str(raw.get("title", "")).strip(),
        notes=str(raw.get("notes", "")).strip(),
    )

    # Final guard: no required field blank.
    for f in REQUIRED_ENRICHMENT_FIELDS:
        if not str(getattr(enrichment, f)).strip():
            raise EnrichmentValidationError(f"required field blank after validation: {f}")

    return enrichment, warnings
