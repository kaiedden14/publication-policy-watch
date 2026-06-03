"""Smoke test: the Streamlit dashboard script runs without raising on every page.

Uses Streamlit's headless AppTest, so it executes the actual app script (not just imports).
"""

from pathlib import Path

import pytest

APP = str(Path(__file__).resolve().parent.parent / "dashboard" / "app.py")

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest


def _run():
    return AppTest.from_file(APP, default_timeout=60).run()


def test_default_page_renders():
    at = _run()
    assert not at.exception


def test_all_pages_render():
    at = _run()
    for label in ["Latest Updates", "Quarterly Report", "Admin - Discover & Review"]:
        at.sidebar.radio[0].set_value(label).run()
        assert not at.exception, f"exception on page: {label}"
