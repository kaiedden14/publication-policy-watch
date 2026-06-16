"""Documents router: create (URLs/upload), list+filter, detail, approve/reject."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
)
from sqlmodel import Session, select

from ..models import Document, PENDING, PROCESSING, PUBLISHED, REJECTED, new_id, quarter_of
from ..schemas import (
    CreateDocumentsIn,
    CreateDocumentsOut,
    DocumentListOut,
    DocumentOut,
    ReviewIn,
)
from ..services.ingest import process_document
from .deps import require_admin, session_dep

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("", response_model=CreateDocumentsOut, dependencies=[Depends(require_admin)])
def create_documents(
    payload: CreateDocumentsIn,
    background: BackgroundTasks,
    session: Session = Depends(session_dep),
):
    created, skipped = [], []
    for url in payload.urls:
        url = url.strip()
        if not url:
            continue
        existing = session.exec(select(Document).where(Document.url == url)).first()
        if existing:
            skipped.append(url)
            continue
        doc = Document(url=url, month=payload.month, quarter=quarter_of(payload.month),
                       status=PROCESSING, title=url)
        session.add(doc)
        session.commit()
        session.refresh(doc)
        background.add_task(process_document, doc.id, url=url, month=payload.month)
        created.append(DocumentOut.model_validate(doc))
    return CreateDocumentsOut(created=created, skipped=skipped)


@router.post("/upload", response_model=DocumentOut, dependencies=[Depends(require_admin)])
async def upload_document(
    background: BackgroundTasks,
    month: str = Form(...),
    file: UploadFile = File(...),
    session: Session = Depends(session_dep),
):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="empty file")
    placeholder = f"upload://pending/{new_id()}/{file.filename}"
    doc = Document(url=placeholder, month=month, quarter=quarter_of(month),
                   status=PROCESSING, title=file.filename or "Uploaded document")
    session.add(doc)
    session.commit()
    session.refresh(doc)
    background.add_task(process_document, doc.id, content=content,
                        filename=file.filename, month=month)
    return DocumentOut.model_validate(doc)


@router.get("", response_model=DocumentListOut)
def list_documents(
    session: Session = Depends(session_dep),
    q: str | None = None,
    regulator: str | None = None,
    theme: str | None = None,
    segment: str | None = None,
    quarter: str | None = None,
    status: str | None = None,
    priority: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
):
    rows = session.exec(select(Document)).all()

    def keep(d: Document) -> bool:
        if regulator and d.source_org != regulator:
            return False
        if theme and d.sub_theme != theme:
            return False
        if segment and segment not in (d.affected_segments or []):
            return False
        if quarter and d.quarter != quarter:
            return False
        if status and d.status != status:
            return False
        if priority and d.priority != priority:
            return False
        if q:
            hay = f"{d.title} {d.key_summary} {d.meaning} {' '.join(d.key_points or [])}".lower()
            if q.lower() not in hay:
                return False
        return True

    filtered = [d for d in rows if keep(d)]
    filtered.sort(key=lambda d: (d.month or "", d.created_at), reverse=True)
    total = len(filtered)
    start = (page - 1) * page_size
    items = filtered[start:start + page_size]
    return DocumentListOut(
        items=[DocumentOut.model_validate(d) for d in items],
        total=total, page=page, page_size=page_size,
    )


@router.get("/{doc_id}", response_model=DocumentOut)
def get_document(doc_id: str, session: Session = Depends(session_dep)):
    doc = session.get(Document, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="document not found")
    return DocumentOut.model_validate(doc)


@router.post("/{doc_id}/approve", response_model=DocumentOut,
             dependencies=[Depends(require_admin)])
def approve_document(doc_id: str, payload: ReviewIn, session: Session = Depends(session_dep)):
    doc = session.get(Document, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="document not found")
    if doc.status not in (PENDING, REJECTED):
        raise HTTPException(status_code=409, detail=f"cannot approve from status '{doc.status}'")
    doc.status = PUBLISHED
    doc.approved_by = payload.approver or "admin"
    doc.published_at = datetime.now(timezone.utc)
    session.add(doc)
    session.commit()
    session.refresh(doc)
    return DocumentOut.model_validate(doc)


@router.post("/{doc_id}/reject", response_model=DocumentOut,
             dependencies=[Depends(require_admin)])
def reject_document(doc_id: str, payload: ReviewIn, session: Session = Depends(session_dep)):
    doc = session.get(Document, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="document not found")
    doc.status = REJECTED
    doc.published_at = None
    session.add(doc)
    session.commit()
    session.refresh(doc)
    return DocumentOut.model_validate(doc)
