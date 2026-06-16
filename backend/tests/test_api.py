"""API tests using an in-memory SQLite DB and the dry-run agent (no API key needed).

Run:  pytest backend/tests -q
"""

from __future__ import annotations

import os

import pytest

# Point the backend at a throwaway file DB and force dry-run before importing the app.
os.environ.setdefault("DATABASE_URL", "sqlite:///./output/test_api.db")
os.environ.pop("ANTHROPIC_API_KEY", None)
os.environ["DISABLE_SEED"] = "1"  # tests start from an empty DB (no auto-seed)


@pytest.fixture()
def client(tmp_path):
    from backend.app import db

    db.reset_engine()
    os.environ["DATABASE_URL"] = f"sqlite:///{tmp_path / 'test.db'}"
    db.reset_engine()
    from fastapi.testclient import TestClient
    from backend.app.main import app
    from backend.app.db import init_db

    init_db()
    with TestClient(app) as c:
        yield c


def _make_doc(client, month="2026-04"):
    """Create one document via file upload (no network) -> processed to 'pending'.

    TestClient runs the BackgroundTask synchronously, so by the time upload returns the
    dry-run ingest has already moved the row to 'pending'.
    """
    files = {"file": ("paper.html", b"<html><body>A note about open banking and payments."
                                      b"</body></html>", "text/html")}
    r = client.post("/documents/upload", data={"month": month}, files=files)
    assert r.status_code == 200, r.text
    return r.json()["id"]


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_create_list_and_filter(client):
    doc_id = _make_doc(client)
    listing = client.get("/documents").json()
    assert listing["total"] == 1
    doc = client.get(f"/documents/{doc_id}").json()
    assert doc["status"] == "pending"          # processed -> pending (review gate)
    assert doc["month"] == "2026-04" and doc["quarter"] == "2026-Q2"
    # search filter
    assert client.get("/documents", params={"q": "zzzznotpresent"}).json()["total"] == 0


def test_approve_reject_flow(client):
    doc_id = _make_doc(client)
    approved = client.post(f"/documents/{doc_id}/approve", json={"approver": "kai"}).json()
    assert approved["status"] == "published" and approved["approved_by"] == "kai"
    rejected = client.post(f"/documents/{doc_id}/reject", json={"approver": "kai"}).json()
    assert rejected["status"] == "rejected"


def test_stats_timeline_meta(client):
    doc_id = _make_doc(client)
    client.post(f"/documents/{doc_id}/approve", json={"approver": "kai"})
    stats = client.get("/stats").json()
    assert stats["total_documents"] == 1 and stats["published"] == 1
    tl = client.get("/timeline").json()
    assert tl["quarters"][0]["quarter"] == "2026-Q2"
    meta = client.get("/meta").json()
    assert "Crypto & Digital Assets" in meta["segments"]


def test_reports_generate_and_pdf(client):
    doc_id = _make_doc(client)
    client.post(f"/documents/{doc_id}/approve", json={"approver": "kai"})
    created = client.post("/reports", json={"year": 2026, "quarter": 2}).json()
    rid = created["id"]
    # Drive generation synchronously (dry-run synthesis).
    from backend.app.services.reports import generate_report_job
    generate_report_job(rid, 2026, 2)
    report = client.get(f"/reports/{rid}").json()
    assert report["status"] == "ready" and report["content_md"]
    pdf = client.get(f"/reports/{rid}/pdf")
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
