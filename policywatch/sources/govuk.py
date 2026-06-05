"""gov.uk Search API connector (HM Treasury, HMRC, and other gov.uk organisations).

The gov.uk Search API is free, keyless, and returns clean JSON. We query per organisation,
ordered by publication date, and keep results whose public_timestamp falls in the window.
Docs: https://www.gov.uk/api/search.json
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Iterable

import requests

from ..models import Publication
from .base import Source

# Map gov.uk document types to the tracker's Publication Type vocabulary.
DOC_TYPE_MAP = {
    "news_story": "News Story",
    "press_release": "Press Release",
    "speech": "Speech",
    "consultation": "Consultation Paper",
    "open_consultation": "Consultation Paper",
    "closed_consultation": "Consultation Paper",
    "policy_paper": "Policy Statement",
    "guidance": "Guidance",
    "research": "Research Report",
    "independent_report": "Research Report",
    "corporate_report": "Research Report",
    "impact_assessment": "Research Report",
    "detailed_guide": "Guidance",
}

# Map gov.uk organisation slugs to the tracker's Source Organisation vocabulary.
ORG_MAP = {
    "hm-treasury": "HM Treasury",
    "hm-revenue-customs": "HM Treasury",  # HMRC logged under HMT umbrella in tracker style
    "competition-and-markets-authority": "CMA",
    "department-for-science-innovation-and-technology": "Other",
}


class GovUkSource(Source):
    name = "govuk"

    def __init__(self, cfg: dict):
        self.organisations = cfg.get("organisations", [])
        self.taxonomy = cfg.get("taxonomy")  # optional topic taxon filter (str or list)
        self.api_url = cfg.get("api_url", "https://www.gov.uk/api/search.json")
        self.base_url = cfg.get("base_url", "https://www.gov.uk")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "policywatch/0.1 (+FinTechWest)"})

    def discover(self, start: date, end: date) -> Iterable[Publication]:
        for org in self.organisations:
            yield from self._discover_org(org, start, end)

    def _discover_org(self, org: str, start: date, end: date) -> Iterable[Publication]:
        # Filter by the specific document types we care about (repeated param = OR). This
        # captures consultations and policy papers as well as news/press/speeches, while
        # excluding gov.uk noise (services, transparency data, FOI releases, etc.).
        params = {
            "filter_organisations": org,
            "filter_content_store_document_type": list(DOC_TYPE_MAP.keys()),
            "order": "-public_timestamp",
            "count": 200,
            "fields": "title,link,public_timestamp,content_store_document_type",
        }
        if self.taxonomy:
            # Restrict to a topic taxon (e.g. Financial services) to cut non-finance noise.
            params["filter_part_of_taxonomy_tree"] = self.taxonomy
        try:
            resp = self.session.get(self.api_url, params=params, timeout=30)
            resp.raise_for_status()
            results = resp.json().get("results", [])
        except (requests.RequestException, ValueError) as exc:
            print(f"  [govuk] warning: {org} query failed: {exc}")
            return

        source_org = ORG_MAP.get(org, "Other")
        for item in results:
            ts = item.get("public_timestamp")
            if not ts:
                continue
            pub_date = datetime.fromisoformat(ts.replace("Z", "+00:00")).date()
            if pub_date < start:
                # Results are date-ordered desc; once we pass the window we can stop.
                break
            if pub_date > end:
                continue
            doc_type = item.get("content_store_document_type", "")
            link = item.get("link", "")
            url = link if link.startswith("http") else f"{self.base_url}{link}"
            yield Publication(
                source_org=source_org,
                title=item.get("title", "").strip(),
                url=url,
                pub_type=DOC_TYPE_MAP.get(doc_type, "Other"),
                date_published=pub_date.isoformat(),
            )
