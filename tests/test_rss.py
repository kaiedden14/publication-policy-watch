from policywatch.sources.rss import RssSource


def test_parses_fca_custom_date():
    d = RssSource._entry_date({"published": "Friday, May 29, 2026 - 05:02"})
    assert d is not None and d.isoformat() == "2026-05-29"


def test_parses_rfc822_via_struct():
    # When feedparser supplies a parsed struct, it is used directly.
    import time
    from types import SimpleNamespace
    entry = SimpleNamespace(published_parsed=time.struct_time((2026, 4, 15, 9, 0, 0, 0, 0, 0)))
    assert RssSource._entry_date(entry).isoformat() == "2026-04-15"


def test_unparseable_date_returns_none():
    assert RssSource._entry_date({"published": "sometime soon"}) is None


def test_tag_maps_to_publication_type():
    assert RssSource._entry_type({"tags": [{"term": "Policy statements"}]}) == "Policy Statement"
    assert RssSource._entry_type({"tags": [{"term": "Press Releases"}]}) == "Press Release"
    assert RssSource._entry_type({"tags": []}) is None
