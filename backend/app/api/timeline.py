"""Timeline router."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from ..models import Document, PUBLISHED
from ..schemas import TimelineOut
from ..services.timeline import build_timeline
from .deps import session_dep

router = APIRouter(prefix="/timeline", tags=["timeline"])


@router.get("", response_model=TimelineOut)
def get_timeline(session: Session = Depends(session_dep)):
    docs = session.exec(select(Document).where(Document.status == PUBLISHED)).all()
    return build_timeline(list(docs))
