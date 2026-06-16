"""The Enricher: build the (cacheable) system prompt and produce a validated Enrichment."""

from __future__ import annotations

from pathlib import Path

from ..config import Config, REPO_ROOT
from ..models import Enrichment, Publication
from .client import LLMClient, build_client
from .schema import validate, EnrichmentValidationError


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


class Enricher:
    def __init__(self, cfg: Config, client: LLMClient | None = None):
        self.cfg = cfg
        self.client = client or build_client(cfg)
        self.system_prompt = self._build_system_prompt()

    @property
    def is_dry_run(self) -> bool:
        return self.client.is_dry_run

    def _build_system_prompt(self) -> str:
        vocab = self.cfg.vocab
        style = _read(REPO_ROOT / "config" / "style_guide.md")
        few_shot = _read(REPO_ROOT / "config" / "few_shot.md")
        focus = ", ".join(self.cfg.get("thematic_focus", []))

        def opts(key: str) -> str:
            return "\n".join(f"  - {v}" for v in vocab[key])

        return f"""You are a regulatory-intelligence analyst for FinTech West, an organisation
serving the South West UK FinTech community. You read a single UK financial-regulation
publication and produce structured analysis for a research tracker.

FinTech West's thematic priorities are: {focus}.

For the given publication, return a JSON object with exactly these keys:
- "title": the official title of the publication, cleaned up (no source-name suffixes, no
  truncation, no PDF cover-page line breaks). Use the document's own title as printed.
- "primary_theme": one of:
{opts('primary_themes')}
- "sub_theme": one of:
{opts('sub_themes')}
- "key_summary": ONE sentence headline capturing what the publication means for firms (not a
  restatement of the title). Ground it strictly in the source text.
- "key_points": an array of 3 to 5 short strings - the key points a reader needs, each a
  concrete, source-grounded takeaway (what changed, who it affects, dates, thresholds). Do not
  invent figures, dates, or commitments not in the source.
- "affected_segments": an array naming which firm-type segments this publication actually
  affects, chosen ONLY from:
{opts('segments')}
  Use "Cross-sector" when it affects most/all fintech firms. Be selective - do not list a
  segment unless the publication genuinely bears on it.
- "relevance_to_ftw": why it matters specifically to FinTech firms / the South West ecosystem -
  who is affected and how. Be specific, not generic. Speak to the affected segments.
- "relevance_rating": the PRIORITY/significance of this publication for the affected firms -
  one of: High, Medium, Low (High = major impact or act-now deadline; Low = minor/for awareness).
  Assume the item is already in scope; judge how significant it is, not whether it is relevant.
- "trend_signal_flag": a short note on what this signals about the direction of policy, or how
  it connects to a wider trend. One or two sentences.
- "notes": optional follow-up actions; use "" if none.

Editorial standards to follow exactly:
{style}

Worked examples (input -> expected output):
{few_shot}

Respond with ONLY the JSON object - no preamble, no code fences."""

    def enrich(self, pub: Publication) -> tuple[Enrichment, list[str]]:
        """Enrich one publication. Returns (Enrichment, warnings)."""
        raw = self.client.enrich(self.system_prompt, pub)
        return validate(raw, self.cfg)
