"""Stats and meta routers (dashboard numbers + filter vocab)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from ..config import policywatch_config
from ..models import Document
from ..schemas import MetaOut, StatsOut
from ..services.stats import build_stats
from .deps import session_dep

router = APIRouter(tags=["overview"])


@router.get("/stats", response_model=StatsOut)
def get_stats(session: Session = Depends(session_dep)):
    docs = session.exec(select(Document)).all()
    return build_stats(list(docs))


@router.get("/meta", response_model=MetaOut)
def get_meta(session: Session = Depends(session_dep)):
    vocab = policywatch_config().vocab
    docs = session.exec(select(Document)).all()
    quarters = sorted({d.quarter for d in docs if d.quarter}, reverse=True)
    return MetaOut(
        segments=list(vocab.get("segments", [])),
        themes=list(vocab.get("sub_themes", [])),
        sources=list(vocab.get("source_orgs", [])),
        priorities=list(vocab.get("relevance_ratings", ["High", "Medium", "Low"])),
        quarters=quarters,
        statuses=["processing", "pending", "published", "rejected", "failed"],
    )
