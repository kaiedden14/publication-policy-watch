# Publication & Policy Watch - automation proposal

**Prepared for:** FinTech West
**Prepared by:** Kai Edden
**Status:** Phase 1 prototype built and working

---

## 1. The problem

Publication & Policy Watch tracks new output from the UK's financial regulators - the Financial
Conduct Authority (FCA), HM Treasury (HMT), Payment Systems Regulator (PSR), Bank of England
(BoE), Prudential Regulation Authority (PRA), and relevant industry bodies - and turns it into
intelligence the FinTech West community can act on.

Today the monthly pipeline is done by hand: finding new publications across many websites,
reading dense primary material, logging each into the research tracker with a summary, a
relevance judgement, a rating, and trend flags, then writing the monthly brief and quarterly
report. The research-and-logging stage is repetitive and time-consuming, and it scales poorly:
the more sources and themes are covered, the more manual effort each cycle demands. The
analytical work - the judgement about what matters and why - is the valuable part, but it is
crowded out by the mechanical work of finding, reading, and recording.

## 2. The proposal

A tool that automates the mechanical stages of the pipeline and leaves the judgement to a
human. It discovers new publications, fetches and reads them, drafts the tracker fields in the
FinTech West house style, and logs them - with a human approval step in the middle so scope and
quality stay under control.

The aim is not to replace the analyst. It is to remove the repetitive groundwork so the analyst
spends their time on relevance judgement, thematic synthesis, and the quarterly narrative -
the parts that actually differentiate the output.

## 3. What it does

```
Discover  ->  Review (you approve)  ->  Extract  ->  Enrich  ->  Log
 regulator     candidates list           fetch &      classify    structured
 feeds/sites   you tick what's in scope   read text    & summarise  tracker row
```

1. **Discover** - pulls candidate publications for the month from regulator sources.
2. **Review** - presents the candidates; a person ticks which are in scope. Nothing is logged
   without approval.
3. **Extract** - fetches each approved publication and reads its text (web pages and PDFs).
4. **Enrich** - drafts the analytical fields: primary theme, sub-theme, a substantive summary
   of what it *means*, a FinTech West relevance statement, a relevance rating, and a
   trend/signal flag - constrained to the tracker's existing categories and editorial style.
5. **Log** - writes a complete row into the Excel tracker, continuing the numbering and leaving
   no required field blank.

## 4. What is automated, and what stays human

| Stage | Automated | Human |
| --- | --- | --- |
| Finding publications | Yes - across configured sources | Approves the shortlist |
| Reading the source | Yes - web and PDF | - |
| Drafting tracker fields | Yes - first draft | Reviews and edits |
| Relevance judgement | Suggested rating | Confirms / overrides |
| Monthly brief, quarterly report | Drafting support (roadmap) | Owns the narrative |

The human stays in two critical places: deciding what is in scope, and signing off the
analysis. This keeps editorial control and accountability with FinTech West.

## 5. Demonstrated quality

The prototype already runs the full pipeline. The companion file
[`examples/worked_example.md`](../examples/worked_example.md) shows two real April 2026
publications - an HM Treasury payments announcement and an FCA cryptoasset consultation -
enriched from their actual source text into tracker-ready entries that follow the house style
(hyphens not em dashes, full names with abbreviations on first mention, neutral tone toward
regulators, summaries that explain what a publication means rather than restating its title).

A useful side benefit: the tool fills the **trend/signal flag** field, which is currently left
blank across the existing tracker - adding a layer of forward-looking signal to every entry.

## 6. Cost to run

The drafting uses Claude (Anthropic's model). Costs are usage-based and small:

| Activity | Estimated cost |
| --- | --- |
| Enrich and log a month of publications (~30) | ~£3 |
| Monthly brief draft (roadmap feature) | negligible |
| Quarterly report draft (roadmap feature) | ~£1 per draft |

**Estimated total: roughly £3-5 per month.** Discovery itself is free. The tool uses prompt
caching to avoid paying repeatedly for the same instructions. It also runs in a free
**dry-run mode** with no key at all, which is how the prototype is demonstrated.

## 7. Time saved

The tool removes the mechanical effort of locating publications, opening and reading each one,
and typing a first-draft summary and metadata into the tracker. For a typical month this is the
bulk of the hands-on-keyboard time; the analyst's remaining work is review and synthesis. The
saving compounds as coverage grows, because adding a source or a theme is a configuration
change rather than additional manual rounds. (A precise figure depends on volume; the prototype
makes it straightforward to measure on a live month.)

## 7a. The dashboard - a public-facing presentation layer

The tool includes a dashboard that turns the logged findings into a readable, filterable
product - the natural place for the community to consume the intelligence, in place of opening
a spreadsheet. The vision is for this to live on the FinTech West website:

- **Latest updates** - a live feed of new, relevant publications. Each appears as a card with
  its ~5 key points, theme, relevance rating, a one-line "why it matters for FinTech West", and
  a link to the source.
- **Quarterly report** - the same publications synthesised into the thematic quarterly narrative.

It stays current through scheduled discovery, with a crucial safeguard: **nothing is published
without human approval.** Drafts sit in a pending queue; a person approves an entry before it
appears publicly. This keeps the live feel while protecting accuracy and FinTech West's neutral,
authoritative voice.

What exists today is an **internal prototype** of that dashboard, so the concept can be seen and
approved before anything goes on the public site. When adopted, it can be deployed at low cost
(for example via Streamlit Community Cloud, or embedded in the FinTech West site).

## 8. Risks and how they are managed

- **Accuracy / hallucination.** The enricher is given only the publication's own text and is
  instructed not to invent figures, dates, or commitments. Every entry passes a validation step
  before logging, and the human review gate is the final backstop. Outputs cite their source.
- **Source coverage.** HM Treasury and HMRC are covered through the official gov.uk data feed;
  Bank of England through its news feed; other sources (FCA, PSR, OBL) through feeds or a manual
  URL list. Hardening every source is a defined next step, not a blocker - the manual list
  guarantees nothing is forced to be missed in the meantime.
- **Tracker safety.** The tool never writes to the live tracker by default. It works on a copy,
  so the working asset is protected.

## 9. What exists today

A working prototype covering the full workflow end to end, free in dry-run mode:

- **Discovery** across HM Treasury / HMRC (gov.uk API), FCA (news + publications), Bank of
  England (news + publications), and Open Banking Limited, plus a manual URL list - with a
  keyword relevance pre-filter so review starts from the likely in-scope items.
- **Web and PDF extraction** (including encrypted regulator PDFs).
- **Enrichment** with a headline, ~5 key points, FinTech West relevance, rating, and trend
  signal per item (dry-run and live Claude modes), validated against the controlled vocabulary.
- **Approve-before-publish queue** with an audit trail of who approved each item.
- **Safe logging** into a copy of the Excel tracker; the Dashboard tab's counts recalculate
  automatically and the Trend Tracker tab is auto-populated.
- **Outputs:** a monthly working-brief generator and a claim-led quarterly report synthesiser
  (benchmarked to the Q1 2026 structure).
- **Automation:** a scheduled run-cycle that keeps the pending queue current hands-off.
- **The internal dashboard** (Latest Updates feed, Monthly Brief, Quarterly Report, and a
  password-protectable admin panel), with a public-only mode for the eventual website.
- An automated test suite.

## 10. Roadmap

- **Built:** everything in section 9 - the full discover -> review -> enrich -> approve ->
  publish pipeline, the monthly brief and quarterly report generators, scheduling, the audit
  trail, and the branded dashboard with public/admin separation.
- **Next (on adoption):** public deployment on the FinTech West website; turning on real
  (funded) Claude enrichment; broadening source coverage (PSR/PRA specifics) and tuning the
  relevance filter; and a shared hosted datastore for multiple editors.

## 11. The ask

A decision in principle to adopt the tool for the Q2/Q3 2026 cycles, and a small monthly budget
(~£3-5) for the model usage. With that in place, Phase 2 turns the prototype into a complete,
scheduled monthly-to-quarterly workflow.
