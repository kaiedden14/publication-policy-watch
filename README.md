# Publication & Policy Watch

Regulatory-intelligence automation for **FinTech West**. It tracks new UK financial-regulation
publications, interprets what they mean for FinTech firms, and logs them into the structured
research tracker - turning a manual monthly pipeline into a reviewable, repeatable workflow.

This repository is the **Phase 1 prototype**: the *Enrich + Log* core plus discovery and a
human-review gate. See [`docs/proposal.md`](docs/proposal.md) for the full vision and roadmap.

---

## Product app (FastAPI + Next.js)

A product-grade web app now wraps the agent: a **FastAPI** backend (`backend/`) exposing a JSON
API over the existing `policywatch` pipeline (untouched, via `backend/app/agent/facade.py`), and a
**Next.js + TypeScript + Tailwind** frontend (`frontend/`) with five views — dashboard, document
library (search/filter + add by URL or file), document detail, regulatory timeline, and quarterly
reports with **server-side PDF export**. SQLite is the store (`output/policywatch.db`); the Streamlit
app + CLI remain as legacy.

### Run it

```bash
# 1. Backend  (http://localhost:8000  - interactive docs at /docs)
cd ~/Documents/publication-policy-watch && source .venv/bin/activate
pip install -r requirements.txt
python scripts/import_store.py            # one-time: migrate store.json -> DB
uvicorn backend.app.main:app --reload

# 2. Frontend (http://localhost:3000)  - in a second terminal
cd ~/Documents/publication-policy-watch/frontend
npm install
npm run dev
```

Real Claude analysis needs `ANTHROPIC_API_KEY` in `.env` (as before); without it the agent runs
in free dry-run mode. Optional `ADMIN_TOKEN` (backend) + `NEXT_PUBLIC_ADMIN_TOKEN` (frontend) gate
the mutating actions.

### Tests
```bash
pytest backend/tests -q        # API + services (in-memory DB, dry-run agent)
```

### Deploy (off your machine)
Run it as three free services — Neon Postgres + Render (backend) + Vercel (frontend) — so the team
just opens a URL. The backend auto-seeds the 8 real documents on first boot. Step-by-step:
[`DEPLOY.md`](DEPLOY.md).

See [`PROGRESS.md`](PROGRESS.md) for build status.

## What it does

The model is **human-curated sources, AI-automated analysis**: you choose which publications
matter (the genuinely editorial decision), and the agent does the rest.

```
Provide URLs  ->  Extract  ->  Enrich  ->  Review & publish  ->  Member outputs
 (you choose)     fetch text   Claude      you approve            segment feed
                                                                   + digest + report
```

1. **Provide URLs** (primary) - you supply the month's publication links: a per-month file
   (`config/manual_urls_2026-04.txt`) or paste them in the dashboard.
2. **Extract** - fetches each one and pulls out its text (HTML or PDF, including encrypted PDFs).
3. **Enrich** - Claude writes a headline, ~5 key points, the **firm segments it affects**, a
   FinTech West relevance statement, a rating, and a trend/signal flag - constrained to the
   controlled vocabulary and house style. Drafts land in a **pending queue**.
4. **Review & publish** - you approve a pending entry; approval **publishes** it to the dashboard
   feed and appends a validated row to a **copy** of the Excel tracker (never the original). The
   approver is recorded.
5. **Member outputs** - published items power a **segment-aware feed** (members pick their firm
   type and see only what affects them), a **per-segment digest/newsletter** (push), and the
   **quarterly report**.

**Auto-discovery is optional** - a "radar" (the `discover` CLI command) that *suggests* candidates
from gov.uk and regulator feeds in case you missed something. It never publishes on its own.

The dashboard (below) drives this pipeline from a UI and presents the member-facing outputs.

## Cost / API key

- **No key = free dry-run.** With no `ANTHROPIC_API_KEY`, enrichment produces clearly-labelled
  placeholder output so the whole pipeline runs end-to-end at no cost. Ideal for demos.
- **With a key**, it calls Claude (Sonnet) with prompt caching. Estimated run cost is roughly
  £3-5/month for a typical month of publications.

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# PRIMARY FLOW -------------------------------------------------------------
# 1. Put the month's chosen URLs in config/manual_urls_2026-04.txt (one per line),
#    or pass them inline. Then ingest -> the agent reads & drafts each one:
python -m policywatch.cli ingest --month 2026-04
python -m policywatch.cli ingest --month 2026-04 --url https://www.fca.org.uk/publication/...

# 2. Review and publish (or do this in the dashboard)
python -m policywatch.cli review --status pending
python -m policywatch.cli publish --id <id> --by yourname # -> feed + tracker copy
python -m policywatch.cli reject  --id <id>

# 3. Member outputs
python -m policywatch.cli digest --segment "Payments & Open Banking" --min-rating High
#                                                          # per-segment newsletter (.md)
python -m policywatch.cli report --year 2026 --quarter 2  # quarterly report (.md)
python -m policywatch.cli brief  --month 2026-04          # monthly working brief (.md, optional)

# OPTIONAL: auto-discovery radar (suggests candidates you might have missed) ----
python -m policywatch.cli discover --month 2026-04        # -> output/candidates_2026-04.csv
#   tick include=yes on rows you want ('suggested' column flags likely-relevant ones), then:
python -m policywatch.cli enrich --month 2026-04          # -> pending queue

# Real enrichment instead of free dry-run
export ANTHROPIC_API_KEY=sk-ant-...
python -m policywatch.cli ingest --month 2026-04
```

Discovery covers HM Treasury / HMRC (gov.uk API - news, consultations, policy papers, and
guidance), the FCA (news + publications), the Bank of England (news + publications), and Open
Banking Limited (feed), plus a manual URL list. Discovery is not theme-limited: it pulls
everything the sources publish, and the enricher classifies each item across the full taxonomy
(payments, digital assets, AI in finance, consumer protection, operational resilience,
cybersecurity). A keyword relevance pre-filter pre-ticks the likely in-scope items so review is
faster - the reviewer still sees, and can include, everything else.

## Scheduling (keep the feed current)

`run-cycle` is designed to be scheduled; the store de-duplicates by URL, so repeated runs only
add genuinely new items (always as *pending* - a human still approves). A wrapper script is
provided:

```bash
# Weekly, Mondays 08:00, via cron:
0 8 * * 1 /full/path/to/publication-policy-watch/scripts/run_cycle.sh >/dev/null 2>&1
```

For real enrichment on a schedule, set `ANTHROPIC_API_KEY` in that environment; otherwise it
runs free in dry-run mode. Logs go to `output/run_cycle.log`.

## Dashboard

```bash
streamlit run dashboard/app.py
```

Views:
- **Latest Updates** (member-facing) - pick **Your segment** (payments, crypto, lending, etc.)
  and see only the publications that affect your kind of firm, each as a card with ~5 key points,
  the affected segments, relevance rating, the "why it matters" line, and a source link.
- **Quarterly Report** - the published entries synthesised into a claim-led report (downloadable).
- **Admin** (operator-only) - (1) **add publications by URL** -> the agent reads & drafts them;
  (2) build a **per-segment digest/newsletter**; (3) **review & publish** the pending queue.
  Approval publishes to the feed + tracker and records who approved it.

This is a prototype of what a public FinTech West member service could look like. Nothing is
published without human approval.

### Deployment / access control

For a public deployment, two environment variables control access:

| Variable | Effect |
| --- | --- |
| `POLICYWATCH_PUBLIC_ONLY=1` | Hides the Admin view entirely - the public, read-only site. |
| `POLICYWATCH_ADMIN_PASSWORD=...` | Requires this password before the Admin/approval controls load. |

Run two instances (one public-only for the website, one internal with the password) against the
same data, or use them as needed locally.

## Configuration

Everything is in [`config/`](config/):
- `config.yaml` - sources, paths, model, and the controlled vocabulary.
- `style_guide.md` - the editorial standards injected into every prompt.
- `few_shot.md` - real tracker entries that calibrate the enricher.
- `manual_urls.txt` - extra URLs to fold into discovery.

The live tracker is read-only input (path set in `config.yaml`); all writes go to `output/`.

## Tests

```bash
pip install pytest
pytest
```
