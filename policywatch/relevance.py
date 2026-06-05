"""FinTech relevance pre-filter.

Discovery returns everything the sources publish, including general financial-services items
that are not FinTech (banking conduct, enforcement notices, appointments, sanctions admin).
This filter flags only items that are specifically about FinTech - digital finance: payments
and open banking, digital assets/crypto, AI in finance, and FinTech innovation/regulation.
It is title-based and used to fill the read-only `suggested` column as guidance; the reviewer
always has the final say. (For semantic "is this FinTech" judgement, an AI triage pass is the
intended upgrade once an API key is available.)
"""

from __future__ import annotations

import re

from .config import Config
from .models import Publication

# Multi-word phrases (substring match) and single tokens (word-boundary match). Deliberately
# scoped to FinTech - general banking/credit/prudential/enforcement terms are excluded.
DEFAULT_KEYWORDS = [
    # Payments & open banking
    "payment", "open banking", "open finance", "variable recurring payment", "vrp",
    "pisp", "aisp", "account-to-account", "faster payments", "interchange",
    "e-money", "electronic money", "emi", "authorised push payment", "app fraud",
    "smart data", "embedded finance", "bnpl", "buy now pay later", "merchant acqui",
    "digital wallet", "rtgs", "chaps", "pay.uk",
    # Digital assets / crypto
    "crypto", "cryptoasset", "stablecoin", "tokenis", "tokeniz", "digital asset",
    "blockchain", "distributed ledger", "dlt", "web3", "digital pound", "cbdc",
    "central bank digital", "fund tokenis", "digital securit",
    # AI in finance
    "ai", "artificial intelligence", "machine learning", "agentic",
    # FinTech / innovation / regtech
    "fintech", "regtech", "insurtech", "paytech", "sandbox", "regulatory innovation",
    "techsprint", "tech sprint", "innovation hub", "scalebox", "digital identity",
    "smart data", "data (use and access", "consumer duty",
]

# Short alphabetic tokens that must match as a WHOLE word (so "ai" hits "AI" not "air"/"aid").
_WHOLEWORD = {"ai", "vrp", "emi", "dlt", "api", "cbdc", "chaps", "rtgs", "pisp", "aisp", "bnpl"}


def load_keywords(cfg: Config) -> list[str]:
    custom = (cfg.get("relevance", {}) or {}).get("keywords")
    return [k.lower() for k in custom] if custom else DEFAULT_KEYWORDS


def suggest_include(pub: Publication, cfg: Config, keywords: list[str] | None = None) -> bool:
    if getattr(pub, "always_include", False):
        return True  # hand-curated (manual list) - always pre-ticked
    kws = keywords or load_keywords(cfg)
    haystack = (pub.title or "").lower()
    for kw in kws:
        if " " in kw:
            if kw in haystack:                              # multi-word phrase: substring
                return True
        elif kw in _WHOLEWORD:
            if re.search(rf"\b{re.escape(kw)}\b", haystack):  # short token: whole word
                return True
        elif re.search(rf"\b{re.escape(kw)}", haystack):      # stem: word-start boundary
            return True
    return False
