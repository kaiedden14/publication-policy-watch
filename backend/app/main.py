"""FastAPI application for Publication & Policy Watch."""

from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import documents, reports, stats, timeline
from .db import init_db
from .seed import seed_if_empty

app = FastAPI(
    title="Publication & Policy Watch API",
    version="1.0.0",
    description="Regulatory-intelligence backend wrapping the policywatch agent pipeline.",
)

# CORS. By default allow any origin (the read API is public, and write actions are guarded by
# the X-Admin-Token header, not cookies). Set FRONTEND_ORIGINS to a comma-separated allow-list
# to lock it down to specific domains instead. Vercel issues several URLs (production + previews),
# so the open default avoids per-URL CORS breakage.
_origins_env = os.environ.get("FRONTEND_ORIGINS", "").strip()
if _origins_env and _origins_env != "*":
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in _origins_env.split(",") if o.strip()],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
else:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,  # required when using the "*" wildcard
        allow_methods=["*"],
        allow_headers=["*"],
    )


@app.on_event("startup")
def _startup() -> None:
    init_db()
    if not os.environ.get("DISABLE_SEED"):
        seed_if_empty()  # populate a fresh/hosted DB with the committed snapshot


@app.get("/health", tags=["overview"])
def health() -> dict:
    return {"status": "ok"}


app.include_router(documents.router)
app.include_router(timeline.router)
app.include_router(reports.router)
app.include_router(stats.router)
