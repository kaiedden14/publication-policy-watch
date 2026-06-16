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

_origins = os.environ.get(
    "FRONTEND_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
).split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _origins if o.strip()],
    allow_credentials=True,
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
