"""Configuration loading and path resolution.

Loads config/config.yaml, resolves paths (expanding ~ and making relative paths
repo-relative), and reads the Anthropic API key from the environment (.env supported).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = REPO_ROOT / "config" / "config.yaml"

# Load the repo-root .env explicitly so the key is found regardless of the working
# directory (Streamlit, cron, or running from elsewhere all work).
try:
    from dotenv import load_dotenv

    load_dotenv(REPO_ROOT / ".env")
except Exception:  # python-dotenv is optional at runtime
    pass


class Config:
    """Thin wrapper around the parsed YAML with helpers."""

    def __init__(self, data: dict[str, Any], config_path: Path):
        self._data = data
        self.config_path = config_path

    # --- generic access ---------------------------------------------------
    def __getitem__(self, key: str) -> Any:
        return self._data[key]

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    # --- paths ------------------------------------------------------------
    def resolve_path(self, raw: str) -> Path:
        """Expand ~ and resolve relative paths against the repo root."""
        p = Path(os.path.expanduser(raw))
        if not p.is_absolute():
            p = REPO_ROOT / p
        return p

    @property
    def tracker_source(self) -> Path:
        return self.resolve_path(self._data["paths"]["tracker_source"])

    @property
    def output_dir(self) -> Path:
        return self.resolve_path(self._data["paths"]["output_dir"])

    @property
    def cache_dir(self) -> Path:
        return self.resolve_path(self._data["paths"]["cache_dir"])

    @property
    def store_path(self) -> Path:
        raw = self._data["paths"].get("store", None)
        return self.resolve_path(raw) if raw else (self.output_dir / "store.json")

    # --- vocabulary -------------------------------------------------------
    @property
    def vocab(self) -> dict[str, Any]:
        return self._data["vocabulary"]

    def normalise_primary_theme(self, value: str) -> str:
        """Apply the alias map (e.g. 'Regulation' -> 'Regulation & Policy')."""
        aliases = self.vocab.get("primary_theme_aliases", {}) or {}
        return aliases.get(value.strip(), value.strip())

    # --- llm --------------------------------------------------------------
    @property
    def llm(self) -> dict[str, Any]:
        return self._data.get("llm", {})

    @staticmethod
    def api_key() -> str | None:
        key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
        return key or None

    @property
    def dry_run(self) -> bool:
        """No key -> dry-run automatically."""
        return self.api_key() is None


def load_config(path: str | Path | None = None) -> Config:
    config_path = Path(path) if path else DEFAULT_CONFIG_PATH
    with open(config_path, "r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    return Config(data, config_path)
