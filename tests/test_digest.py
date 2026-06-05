from datetime import datetime, timezone

from policywatch.store import Store, Entry, PUBLISHED
from policywatch.digest import entries_for_segment


def _add(store, title, segments, rating):
    store._entries.append(Entry(
        id=title, status=PUBLISHED, source_org="FCA", title=title, url="http://" + title,
        pub_type="Guidance", date_published="1st May", primary_theme="Regulation & Policy",
        sub_theme="Payments & Open Banking", key_summary="summary", key_points=["a", "b"],
        affected_segments=segments, relevance_to_ftw="why", relevance_rating=rating,
        trend_signal_flag="signal", published_at=datetime.now(timezone.utc).isoformat(),
    ))


def test_segment_and_rating_filter(tmp_path):
    s = Store(tmp_path / "store.json")
    _add(s, "PayHigh", ["Payments & Open Banking"], "High")
    _add(s, "CryptoMed", ["Crypto & Digital Assets"], "Medium")
    _add(s, "CrossLow", ["Cross-sector"], "Low")
    _add(s, "CrossHigh", ["Cross-sector"], "High")

    got = [e.title for e in entries_for_segment(s, "Payments & Open Banking",
                                                since_days=30, min_rating="Medium")]
    assert "PayHigh" in got        # in segment
    assert "CrossHigh" in got      # cross-sector always included
    assert "CryptoMed" not in got  # different segment
    assert "CrossLow" not in got   # below min rating


def test_high_relevance_sorted_first(tmp_path):
    s = Store(tmp_path / "store.json")
    _add(s, "Med", ["Cross-sector"], "Medium")
    _add(s, "High", ["Cross-sector"], "High")
    titles = [e.title for e in entries_for_segment(s, "All segments", min_rating="Low")]
    assert titles[0] == "High"  # highest relevance first
