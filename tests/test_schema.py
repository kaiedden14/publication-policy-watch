from policywatch.config import load_config
from policywatch.enrich.schema import validate, EnrichmentValidationError
import pytest

cfg = load_config()


def _base():
    return {
        "primary_theme": "Regulation",  # alias -> should normalise
        "sub_theme": "Payments & Open Banking",
        "key_summary": "Something meaningful.",
        "relevance_to_ftw": "Affects PISPs.",
        "relevance_rating": "high",  # lowercase -> coerce
        "trend_signal_flag": "A signal.",
        "notes": "",
    }


def test_normalises_and_coerces():
    enr, warnings = validate(_base(), cfg)
    assert enr.primary_theme == "Regulation & Policy"  # alias applied
    assert enr.relevance_rating == "High"              # case-coerced
    assert enr.sub_theme == "Payments & Open Banking"


def test_invalid_subtheme_coerced_to_other():
    raw = _base()
    raw["sub_theme"] = "Quantum Banking"
    enr, warnings = validate(raw, cfg)
    assert enr.sub_theme == "Other"
    assert any("sub_theme" in w for w in warnings)


def test_blank_required_field_raises():
    raw = _base()
    raw["key_summary"] = "   "
    with pytest.raises(EnrichmentValidationError):
        validate(raw, cfg)


def test_key_points_parsed_from_list():
    raw = _base()
    raw["key_points"] = ["- First point", "Second point", "  "]
    enr, _ = validate(raw, cfg)
    assert enr.key_points == ["First point", "Second point"]


def test_key_points_missing_derives_from_summary():
    raw = _base()
    raw.pop("key_points", None)
    enr, warnings = validate(raw, cfg)
    assert enr.key_points == [raw["key_summary"]]
    assert any("key_points" in w for w in warnings)


def test_affected_segments_coerced_and_deduped():
    raw = _base()
    raw["affected_segments"] = ["payments & open banking", "not a real segment", "Payments & Open Banking"]
    enr, _ = validate(raw, cfg)
    assert "Payments & Open Banking" in enr.affected_segments
    assert "Cross-sector" in enr.affected_segments  # invalid coerced to default
    assert len(enr.affected_segments) == len(set(enr.affected_segments))  # deduped


def test_affected_segments_default_cross_sector():
    raw = _base()
    raw.pop("affected_segments", None)
    enr, _ = validate(raw, cfg)
    assert enr.affected_segments == ["Cross-sector"]
