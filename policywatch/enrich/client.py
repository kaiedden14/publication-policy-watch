"""LLM clients.

`build_client` returns an `AnthropicClient` when ANTHROPIC_API_KEY is set, otherwise a
`DryRunClient` so the whole pipeline runs with no key and no cost. Both return a raw dict
(pre-validation) for a given publication; the static system prompt is built by the Enricher
and is prompt-cached by the Anthropic client to minimise repeat-run cost.
"""

from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod

from ..config import Config
from ..models import Publication

# Keyword hints used by the dry-run stub to make demo output look plausible.
_SUBTHEME_HINTS = {
    "Digital Assets / Crypto / Web3": ["crypto", "stablecoin", "tokenis", "digital asset", "blockchain", "dlt"],
    "Payments & Open Banking": ["payment", "open banking", "open finance", "vrp", "interchange", "psr"],
    "AI in Finance": [" ai ", "artificial intelligence", "machine learning", "agentic"],
    "Consumer Protection": ["consumer duty", "consumer protection", "vulnerable", "fair value"],
    "Operational Resilience": ["operational resilience", "outsourc", "third party", "critical"],
    "Cybersecurity": ["cyber", "security breach", "fraud"],
}

# Dry-run mapping from sub-theme to an affected firm-type segment.
_SUBTHEME_TO_SEGMENT = {
    "Digital Assets / Crypto / Web3": "Crypto & Digital Assets",
    "Payments & Open Banking": "Payments & Open Banking",
    "AI in Finance": "Cross-sector",
    "Consumer Protection": "Cross-sector",
    "Operational Resilience": "RegTech & Compliance",
    "Cybersecurity": "RegTech & Compliance",
}


class LLMClient(ABC):
    is_dry_run: bool = False

    @abstractmethod
    def enrich(self, system_prompt: str, pub: Publication) -> dict:
        """Return a raw enrichment dict (pre-validation) for one publication."""
        raise NotImplementedError


class DryRunClient(LLMClient):
    """Deterministic, clearly-labelled stub. No network, no cost."""

    is_dry_run = True

    def enrich(self, system_prompt: str, pub: Publication) -> dict:
        haystack = f"{pub.title}\n{(pub.raw_text or '')[:2000]}".lower()
        sub_theme = "Other"
        for theme, kws in _SUBTHEME_HINTS.items():
            if any(k in haystack for k in kws):
                sub_theme = theme
                break
        text = re.sub(r"\s+", " ", (pub.raw_text or pub.title or "").strip())
        # Crude sentence split to fabricate a few plausible-looking points for the demo.
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.strip()) > 25]
        points = [f"[DRY RUN] {s[:160]}" for s in sentences[:4]] or [
            "[DRY RUN] Placeholder key point - set ANTHROPIC_API_KEY for real analysis."
        ]
        return {
            "title": pub.title,  # dry-run keeps the extracted title
            "primary_theme": "Regulation & Policy",
            "sub_theme": sub_theme,
            "key_summary": f"[DRY RUN] {text[:200]}" if text else "[DRY RUN] No text extracted.",
            "key_points": points,
            "affected_segments": [_SUBTHEME_TO_SEGMENT.get(sub_theme, "Cross-sector")],
            "relevance_to_ftw": "[DRY RUN] Placeholder relevance statement - set ANTHROPIC_API_KEY for real analysis.",
            "relevance_rating": "Medium",
            "trend_signal_flag": "[DRY RUN] Placeholder trend/signal flag.",
            "notes": "Generated in dry-run mode (no API key).",
        }


class AnthropicClient(LLMClient):
    """Real enrichment via the Claude API, with prompt caching on the system block."""

    def __init__(self, cfg: Config):
        from anthropic import Anthropic

        self.client = Anthropic(api_key=cfg.api_key())
        self.model = cfg.llm.get("model", "claude-sonnet-4-6")
        self.max_tokens = cfg.llm.get("max_tokens", 1500)
        self.use_cache = cfg.llm.get("prompt_cache", True)

    def enrich(self, system_prompt: str, pub: Publication) -> dict:
        system_block = {"type": "text", "text": system_prompt}
        if self.use_cache:
            system_block["cache_control"] = {"type": "ephemeral"}

        user_text = (
            f"Source Organisation: {pub.source_org}\n"
            f"Publication Title: {pub.title}\n"
            f"Publication Type: {pub.pub_type or 'unknown'}\n"
            f"Date Published: {pub.date_published or 'unknown'}\n"
            f"URL: {pub.url}\n\n"
            f"--- SOURCE TEXT (verbatim, may be truncated) ---\n"
            f"{pub.raw_text or '(no text could be extracted)'}\n"
        )

        resp = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=[system_block],
            messages=[{"role": "user", "content": user_text}],
        )
        text = "".join(block.text for block in resp.content if block.type == "text")
        return _parse_json(text)

    def complete(self, system: str, user: str, max_tokens: int = 3000) -> str:
        """Free-form completion (used by the quarterly synthesiser)."""
        resp = self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=[{"type": "text", "text": system}],
            messages=[{"role": "user", "content": user}],
        )
        return "".join(block.text for block in resp.content if block.type == "text")


def _parse_json(text: str) -> dict:
    """Extract the first JSON object from the model's reply."""
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise


def build_client(cfg: Config) -> LLMClient:
    if cfg.dry_run:
        return DryRunClient()
    return AnthropicClient(cfg)
