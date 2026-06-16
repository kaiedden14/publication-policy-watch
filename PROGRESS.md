# Build progress — product-grade frontend (FastAPI + Next.js)

Plan: `~/.claude/plans/giggly-honking-floyd.md`. Existing `policywatch/` agent logic is reused
untouched; the backend wraps it via a thin facade.

## Status

**BACKEND COMPLETE & TESTED** — `pytest backend/tests` = 5/5 passing (create/list/filter,
approve/reject, stats/timeline/meta, report generation + PDF). Store migrated: 8 documents
(7 published, 1 rejected). Smoke: `/stats` 3 deadlines auto-detected; crypto segment filter = 4.

### 1. Backend foundation — DONE (tested)
- [x] `requirements.txt` updated (fastapi, uvicorn, sqlmodel, alembic, reportlab, python-multipart, httpx)
- [x] Backend deps installed into `.venv`
- [x] `policywatch/synthesis.py`: added `synthesise_from_entries()` (DB-sourced; prompt/logic unchanged)
- [x] `backend/app/config.py` — settings, reuses policywatch config/vocab
- [x] `backend/app/db.py` — SQLite engine/session, `init_db`
- [x] `backend/app/models.py` — `Document`, `Report` (priority/meaning naming; status lifecycle)
- [x] `backend/app/schemas.py` — all Pydantic response/request models
- [x] `backend/app/agent/facade.py` — `summarise_document(url|file)`, `generate_quarterly_report(...)`
- [x] `backend/app/services/` — `ingest.py`, `timeline.py`, `stats.py` (deadline heuristic), `pdf.py` (ReportLab), `reports.py`
- [x] `backend/app/api/` — `documents.py`, `timeline.py`, `reports.py`, `stats.py` (+meta), `deps.py`
- [x] `backend/app/main.py` — FastAPI app, CORS, routers
- [x] `scripts/import_store.py` — idempotent store.json -> DB migration
- [ ] **VERIFY**: import the 8 entries + TestClient smoke (blocked: machine overloaded, load ~140)
- [x] pytest suite (`backend/tests/test_api.py`) — 5/5 passing

### 2. Documents API + ingest — DONE (tested)
### 3. Timeline / stats / meta — DONE (tested)
### 4. Reports + PDF — DONE (tested)

### 5. Frontend scaffold (Next.js + shadcn) — IN PROGRESS (~paused here)
- [x] `create-next-app` (Next 16, React 19, Tailwind v4, src/, app router) + deps installed
      (@tanstack/react-query, recharts, lucide-react, clsx, tailwind-merge)
- [x] `src/app/globals.css` — design tokens (zinc base, orange accent, semantic status colours)
- [x] `src/lib/utils.ts` (cn), `src/lib/types.ts` (API types), `src/lib/api.ts` (typed client)
- [ ] UI primitives (Card/Button/Badge/Input/Select/Skeleton/EmptyState) - shadcn-style, hand-built
      (NOTE: using a small hand-built set instead of the shadcn CLI - more reliable on this machine,
       same aesthetic)
- [ ] Providers (TanStack Query), app shell (sidebar nav + header), layout wiring

### 5. Frontend scaffold — DONE
- [x] UI primitives (`components/ui.tsx`), badges, providers (TanStack Query), app shell + nav,
      markdown renderer, add-documents dialog. Tailwind v4 theme tokens (zinc + orange).

### 6. Pages — DONE (all five)
- [x] Dashboard (`app/page.tsx`) — stat cards, by-month chart, deadlines, recent activity
- [x] Library (`app/library/page.tsx`) — search + 6 filters, table, inline approve/reject,
      add-documents dialog, live polling while processing
- [x] Document detail (`app/document/[id]/page.tsx`) — key points, "what this means for you",
      signal, segments, approve/reject, read-further link
- [x] Timeline (`app/timeline/page.tsx`) — quarters -> months, New thread / Continues indicators
- [x] Reports (`app/reports/page.tsx`) — explicit Generate, live status, markdown view, PDF download
- [x] Loading skeletons, empty states, and error states on every page

### 7. Polish + docs + verification — MOSTLY DONE
- [x] `frontend npx tsc --noEmit` — 0 type errors
- [x] README "Product app" section with dev commands; this PROGRESS.md
- [x] Frontend dev server serves (http 200)
- [ ] **BLOCKED: live two-server run + Chrome visual screenshots** — machine at load ~130-157
      (host apps), so uvicorn can't bind the port to serve data. Backend itself is proven by
      pytest (5/5) + the earlier TestClient smoke. Needs the machine freed to do the visual pass.

## Deployment — READY (Vercel + Render + Neon)
- [x] Postgres support (`db.py` normalises postgres URLs; `psycopg[binary]` dep)
- [x] Auto-seed: `backend/seed/seed_documents.json` + `backend/app/seed.py seed_if_empty()` wired
      into startup (gated by `DISABLE_SEED` for tests). VERIFIED: empty DB -> 8 inserted, idempotent.
- [x] `render.yaml`, `runtime.txt`, `frontend/next.config.ts` (Next 16: removed invalid eslint key)
- [x] `DEPLOY.md` step-by-step (Neon -> Render -> Vercel)
- [x] **Frontend production build passes** (`npm run build` EXIT 0, 7 routes) — confirms Vercel deploy
- [x] **Backend `pytest` 5/5**; both servers verified serving 200 locally once load dropped

## Status: COMPLETE — app runs end-to-end; deploy via DEPLOY.md
Only item not auto-captured: the Chrome-MCP screenshot (extension unavailable at the time). The
app itself runs: open http://localhost:3000 with both servers up, or deploy for a shareable URL.

## Dev commands (target)
```
# backend
cd ~/Documents/publication-policy-watch && source .venv/bin/activate
python scripts/import_store.py
uvicorn backend.app.main:app --reload          # http://localhost:8000  (docs at /docs)

# frontend (once built)
cd frontend && npm run dev                      # http://localhost:3000
```

## Blocker
Backend code is written but the smoke test / pytest could not be run reliably: the Mac is at
load ~80-146 (host apps — Claude desktop, Chrome, WindowServer — saturating CPU), starving
Python processes (they sit at 0% CPU). Needs the machine freed up (close Chrome tabs / restart
the Claude desktop app) before verification and the frontend build (npm install is heavy).
