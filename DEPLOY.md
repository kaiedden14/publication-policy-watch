# Deploying Publication & Policy Watch

The app runs as three free-tier services so it lives entirely off your laptop and the team just
opens a URL:

- **Database** — Neon Postgres
- **Backend (FastAPI)** — Render (persistent Python web service)
- **Frontend (Next.js)** — Vercel

On first boot the backend **auto-seeds** your 8 real April documents (from
`backend/seed/seed_documents.json`), so the deployed app has data immediately. No API key is
required to view it (dry-run summaries); add the key to enable real analysis.

---

## 0. Push the repo to GitHub (once)
```bash
cd ~/Documents/publication-policy-watch
git add -A && git commit -m "Product app + deployment config"
git push
```

## 1. Database — Neon (2 min)
1. Sign up at **neon.tech** → create a project (region: EU / London).
2. Copy the **connection string** (looks like `postgresql://user:pass@ep-xxx.eu-west-2.aws.neon.tech/neondb?sslmode=require`).
   Keep it for step 2.

## 2. Backend — Render (5 min)
1. Sign up at **render.com**, connect your GitHub.
2. **New + → Blueprint**, pick this repo. Render reads `render.yaml` and proposes the
   `policywatch-api` web service.
3. Set the four environment variables (Dashboard → the service → Environment):
   - `DATABASE_URL` = the Neon string from step 1
   - `ANTHROPIC_API_KEY` = your key *(optional — omit for free dry-run summaries)*
   - `ADMIN_TOKEN` = any strong secret you choose (protects approve/publish/ingest)
   - `FRONTEND_ORIGINS` = leave blank for now; fill in after step 3
4. Deploy. When live, open `https://<your-service>.onrender.com/health` → `{"status":"ok"}`
   and `…/stats` → should show 8 documents (auto-seeded). Note the backend URL.

## 3. Frontend — Vercel (3 min)
1. Sign up at **vercel.com**, **Add New → Project**, import this repo.
2. **Important:** set **Root Directory = `frontend`**.
3. Add environment variables:
   - `NEXT_PUBLIC_API_URL` = your Render backend URL (from step 2, no trailing slash)
   - `NEXT_PUBLIC_ADMIN_TOKEN` = the same value as `ADMIN_TOKEN` *(only if you want to
     approve/publish from the deployed UI)*
4. Deploy. Note the Vercel URL (e.g. `https://policywatch.vercel.app`).

## 4. Connect them (1 min)
1. Back in Render → `policywatch-api` → Environment, set
   `FRONTEND_ORIGINS = https://<your-app>.vercel.app` and save (redeploys).
2. Open the Vercel URL — all five pages should load with your documents.

---

## Notes
- **Free-tier cold start:** Render's free service sleeps after ~15 min idle; the first request
  then takes ~30-60s to wake. Fine for demos; upgrade for instant response.
- **Cost:** hosting is free; the only spend is Anthropic usage when you ingest/generate with a key
  (~pennies per document). Without a key it's £0 (dry-run).
- **Re-seeding:** seeding only runs when the DB is empty. To reset, drop the tables in Neon and
  redeploy, or use `scripts/import_store.py` against the Neon `DATABASE_URL` locally.
- **Security:** keep `ADMIN_TOKEN` set in production so the public URL can't be used to publish.
