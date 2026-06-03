from policywatch.config import load_config
from policywatch.enrich import Enricher, DryRunClient
from policywatch.models import Publication, REQUIRED_ENRICHMENT_FIELDS

cfg = load_config()


def test_dryrun_enrichment_is_valid_and_complete():
    enricher = Enricher(cfg, client=DryRunClient())
    assert enricher.is_dry_run
    pub = Publication(
        source_org="FCA",
        title="Cryptoasset Perimeter Guidance",
        url="https://example.org/cp.pdf",
        raw_text="This consultation concerns stablecoin and crypto perimeter rules.",
    )
    enrichment, warnings = enricher.enrich(pub)
    # No required field is blank (honours the tracker's no-blank rule).
    for f in REQUIRED_ENRICHMENT_FIELDS:
        assert str(getattr(enrichment, f)).strip()
    # Keyword detection routes crypto text to the right sub-theme.
    assert enrichment.sub_theme == "Digital Assets / Crypto / Web3"
    assert enrichment.primary_theme in cfg.vocab["primary_themes"]
