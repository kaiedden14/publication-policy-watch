# Few-shot examples for the enricher

These are real entries from the FinTech West tracker, shown as input -> expected output.
They calibrate the model's judgement on theme, sub-theme, summary depth, relevance specificity,
rating, and the trend/signal flag. (Trend flags are illustrative of the expected format; the
current tracker leaves that column blank, which the tool now fills.)

---

## Example 1 - Low relevance

INPUT
- Source: HM Treasury
- Title: Business investment boosted with new tax relief taking effect today
- Type: Press Release
- Date: 1 January 2026

OUTPUT (JSON)
{
  "primary_theme": "Regulation & Policy",
  "sub_theme": "Other",
  "key_summary": "A 40% first-year allowance for plant and machinery takes effect, intended to support business investment and growth. The measure is economy-wide and not targeted at financial services.",
  "key_points": [
    "A 40% first-year allowance for plant and machinery now takes effect",
    "Intended to support business investment and growth",
    "Economy-wide measure, not targeted at financial services"
  ],
  "affected_segments": ["Cross-sector"],
  "relevance_to_ftw": "Marginal. A general investment incentive, not FinTech-specific.",
  "relevance_rating": "Low",
  "trend_signal_flag": "Pro-growth fiscal signalling; watch for FinTech-specific incentives in later fiscal events.",
  "notes": ""
}

---

## Example 2 - Medium relevance

INPUT
- Source: CMA
- Title: CMA launches review of its approach to merger efficiencies
- Type: Press Release
- Date: 15 January 2026

OUTPUT (JSON)
{
  "primary_theme": "Regulation & Policy",
  "sub_theme": "Other",
  "key_summary": "The Competition and Markets Authority (CMA) is reviewing how it weighs merger efficiencies, continuing its stated commitment to growth, investment, and business confidence while protecting consumers.",
  "key_points": [
    "CMA is reviewing how it weighs efficiencies when assessing mergers",
    "Framed as part of a commitment to growth, investment, and business confidence",
    "Consumer protection remains a stated objective",
    "Could ease or reshape M&A conditions for scaling firms"
  ],
  "affected_segments": ["Cross-sector"],
  "relevance_to_ftw": "Indirect relevance - could affect M&A conditions for scaling FinTechs or Big Tech entry into financial services.",
  "relevance_rating": "Medium",
  "trend_signal_flag": "Signals a more growth-oriented competition stance; relevant to exit and consolidation conditions for scaling FinTechs.",
  "notes": ""
}

---

## Example 3 - High relevance

INPUT
- Source: HM Treasury
- Title: AI Champions appointed to help City safely seize AI opportunities
- Type: News Story
- Date: 20 January 2026

OUTPUT (JSON)
{
  "primary_theme": "FinTech Landscape & Environment",
  "sub_theme": "AI in Finance",
  "key_summary": "Two industry figures are appointed to spearhead the rollout of artificial intelligence (AI) in financial services, aiming to drive growth, productivity, and investment while improving customer outcomes, protection, and trust.",
  "key_points": [
    "Two industry figures appointed as AI Champions for financial services",
    "Mandate covers growth, productivity, and investment",
    "Also tasked with improving customer outcomes, protection, and trust",
    "Act as a bridge between industry and regulators",
    "Signals AI adoption in finance is a government policy priority"
  ],
  "affected_segments": ["Cross-sector", "RegTech & Compliance"],
  "relevance_to_ftw": "Government signalling that AI adoption in financial services is a policy priority. The champions act as a bridge between industry and regulators - FinTech West members building AI products should monitor their output for signals on where government expects AI to be deployed first.",
  "relevance_rating": "High",
  "trend_signal_flag": "Early signal of a coordinated UK AI-in-finance agenda; precursor to more concrete AI policy in the regulatory cycle.",
  "notes": ""
}
