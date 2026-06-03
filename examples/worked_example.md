# Worked example - enrichment output quality

These two entries were produced by the enricher from the **actual source text** of real April
2026 publications (fetched live by the tool), following the controlled vocabulary and the
FinTech West editorial standards. They illustrate the quality a funded run produces - the
dry-run mode emits clearly-labelled placeholders instead.

For each, the enricher returns structured JSON; the tool then writes it straight into the
tracker's 15-column schema. Both are shown below.

---

## Entry A - HM Treasury, "UK fintech backed to embrace future payments technology"

- **Source**: HM Treasury (HMT)
- **Type**: News Story
- **Date published**: 21 April 2026
- **URL**: https://www.gov.uk/government/news/uk-fintech-backed-to-embrace-future-payments-technology

```json
{
  "primary_theme": "FinTech Landscape & Environment",
  "sub_theme": "Payments & Open Banking",
  "key_summary": "Announced during Fintech Week in London, HM Treasury (HMT) set out a package to modernise payment services regulation and keep pace with technological change while maintaining consumer protections. The government signalled a forthcoming consultation on payments regulation and appointed a new Wholesale Digital Markets Champion to drive adoption of tokenised digital assets. The substance is directional rather than binding - it frames the regulatory modernisation to come rather than changing rules today.",
  "relevance_to_ftw": "Directly relevant to payments and Open Banking firms in the South West. It confirms a payments regulation consultation is imminent, giving firms a window to prepare responses, and signals government appetite for tokenised wholesale markets - a route worth watching for FinTech West members building in digital assets and settlement.",
  "relevance_rating": "High",
  "trend_signal_flag": "Continuation of the payments modernisation agenda - a forward signal that the promised payments regulation consultation will define the next regulatory cycle for payment service providers.",
  "notes": "Watch for the payments regulation consultation referenced here; log it on publication."
}
```

---

## Entry B - Financial Conduct Authority, "Cryptoasset Perimeter Guidance" (CP26/13)

- **Source**: FCA
- **Type**: Consultation Paper
- **Date published**: 15 April 2026 (responses by 3 June 2026)
- **URL**: https://www.fca.org.uk/publication/consultation/cp26-13.pdf

```json
{
  "primary_theme": "Regulation & Policy",
  "sub_theme": "Digital Assets / Crypto / Web3",
  "key_summary": "The Financial Conduct Authority (FCA) proposes updates to its Perimeter Guidance Manual (PERG 19) to clarify when firms fall inside the new cryptoasset regime created by the Financial Services and Markets Act 2000 (Cryptoassets) Regulations 2026. It sets out when firms need authorisation, which new cryptoasset categories apply, and how the perimeter captures overseas firms soliciting UK retail consumers - meaning firms must establish whether their activity is regulated well ahead of the regime taking effect.",
  "relevance_to_ftw": "High relevance for any South West firm dealing, arranging, safeguarding, or operating platforms in cryptoassets. The guidance determines whether a firm needs FCA authorisation and which permissions apply, so it directly shapes whether a business model is viable inside the UK perimeter. Firms currently registered only under the Money Laundering Regulations face a transition to full authorisation.",
  "relevance_rating": "High",
  "trend_signal_flag": "Part of the wider consolidation bringing crypto activity inside the FCA's authorisation, conduct, and safeguarding framework. The 3 June 2026 response deadline feeds the authorisation regime due from October 2027 - an early marker for the next crypto regulatory cycle.",
  "notes": "Consultation closes 3 June 2026; flag for follow-up in the Q2 brief."
}
```

---

*Grounding note:* every claim above is drawn from the cited source documents. The enricher is
instructed not to introduce figures, dates, or commitments absent from the source, and the
human review gate is the backstop before anything is logged.
