from policywatch.config import load_config
from policywatch.models import Publication
from policywatch.relevance import suggest_include

cfg = load_config()


def _pub(title):
    return Publication(source_org="FCA", title=title, url="http://x")


def test_relevant_titles_included():
    assert suggest_include(_pub("FCA consults on cryptoasset perimeter"), cfg)
    assert suggest_include(_pub("New rules for open banking payments"), cfg)
    assert suggest_include(_pub("AI in financial services: a discussion paper"), cfg)


def test_irrelevant_titles_excluded():
    assert not suggest_include(_pub("Universal theme park to be UK's top attraction"), cfg)
    assert not suggest_include(_pub("Public asked to help select UK wildlife for coins"), cfg)


def test_short_token_not_matched_inside_word():
    # 'ai' must match the word 'AI' but not appear inside 'maintain'/'air'/'aid'
    assert suggest_include(_pub("AI in financial services: discussion paper"), cfg)
    assert not suggest_include(_pub("Council to maintain local roads"), cfg)
    assert not suggest_include(_pub("New air quality standards announced"), cfg)


def test_general_financial_not_flagged_as_fintech():
    # Financial-services items that are NOT fintech should not be suggested.
    assert not suggest_include(_pub("Banking reforms to boost investment"), cfg)
    assert not suggest_include(_pub("FCA fines and bans broker for misconduct"), cfg)
    assert not suggest_include(_pub("Access to face to face banking services"), cfg)
    assert not suggest_include(_pub("FCA announces new appointments to executive team"), cfg)


def test_fintech_specifics_flagged():
    for t in ["Call for input: the future of tokenisation", "DLT Innovation Challenge 2025",
              "Variable recurring payments go live", "Stablecoin regulation consultation"]:
        assert suggest_include(_pub(t), cfg), t
