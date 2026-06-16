"""Backend settings.

Reuses the policywatch configuration (vocab, model, .env key loading) and adds API-specific
settings. The DB defaults to a SQLite file under output/ (gitignored); override with DATABASE_URL.
"""

from __future__ import annotations

import os

from policywatch.config import REPO_ROOT, Config, load_config

DEFAULT_DB_URL = f"sqlite:///{REPO_ROOT / 'output' / 'policywatch.db'}"


def database_url() -> str:
    return os.environ.get("DATABASE_URL", DEFAULT_DB_URL)


def admin_token() -> str | None:
    """If set, mutating endpoints require this value in the X-Admin-Token header."""
    return os.environ.get("ADMIN_TOKEN") or None


_cfg: Config | None = None


def policywatch_config() -> Config:
    """Cached policywatch Config (vocab, llm settings, paths)."""
    global _cfg
    if _cfg is None:
        _cfg = load_config()
    return _cfg
