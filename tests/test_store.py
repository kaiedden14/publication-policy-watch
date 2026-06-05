from policywatch.models import Enrichment, Publication
from policywatch.store import Entry, Store, PENDING, PUBLISHED, REJECTED


def _entry(url="http://a", title="A"):
    pub = Publication(source_org="FCA", title=title, url=url, pub_type="Guidance",
                      date_published="2026-04-10")
    enr = Enrichment("Regulation & Policy", "Payments & Open Banking", "headline",
                     "relevance", "High", "signal", key_points=["one", "two"])
    return Entry.from_pub_enrichment(pub, enr, month="2026-04")


def test_add_pending_dedupes_by_url(tmp_path):
    store = Store(tmp_path / "store.json")
    assert store.add_pending([_entry(), _entry()]) == 1  # same url -> deduped
    assert store.add_pending([_entry(url="http://b", title="B")]) == 1
    assert len(store.all()) == 2
    assert all(e.status == PENDING for e in store.all())


def test_approve_and_reject_transitions(tmp_path):
    path = tmp_path / "store.json"
    store = Store(path)
    e = _entry()
    store.add_pending([e])
    store.approve(e.id, approver="kai")
    # Reload from disk to confirm persistence.
    reloaded = Store(path)
    got = reloaded.get(e.id)
    assert got.status == PUBLISHED and got.published_at
    assert got.approved_by == "kai"  # audit trail recorded
    reloaded.reject(e.id)
    assert Store(path).get(e.id).status == REJECTED


def test_list_filters(tmp_path):
    store = Store(tmp_path / "store.json")
    store.add_pending([_entry(), _entry(url="http://b", title="B")])
    store.approve(_entry().id)
    assert len(store.list(status=PUBLISHED)) == 1
    assert len(store.list(status=PENDING)) == 1
    assert len(store.list(source_org="FCA")) == 2
    assert len(store.list(source_org="HM Treasury")) == 0
