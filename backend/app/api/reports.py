"""Reports router: generate (background), list, view, PDF download."""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import Response
from sqlmodel import Session, select

from ..models import GENERATING, READY, Report
from ..schemas import CreateReportIn, ReportOut
from ..services.pdf import render_report_pdf
from ..services.reports import generate_report_job
from .deps import require_admin, session_dep

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("", response_model=ReportOut, dependencies=[Depends(require_admin)])
def create_report(
    payload: CreateReportIn,
    background: BackgroundTasks,
    session: Session = Depends(session_dep),
):
    report = Report(year=payload.year, quarter=payload.quarter, status=GENERATING)
    session.add(report)
    session.commit()
    session.refresh(report)
    background.add_task(generate_report_job, report.id, payload.year, payload.quarter)
    return ReportOut.model_validate(report)


@router.get("", response_model=list[ReportOut])
def list_reports(session: Session = Depends(session_dep)):
    rows = session.exec(select(Report).order_by(Report.created_at.desc())).all()
    return [ReportOut.model_validate(r) for r in rows]


@router.get("/{report_id}", response_model=ReportOut)
def get_report(report_id: str, session: Session = Depends(session_dep)):
    report = session.get(Report, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="report not found")
    return ReportOut.model_validate(report)


@router.delete("/{report_id}", status_code=204, dependencies=[Depends(require_admin)])
def delete_report(report_id: str, session: Session = Depends(session_dep)) -> Response:
    report = session.get(Report, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="report not found")
    session.delete(report)
    session.commit()
    return Response(status_code=204)


@router.get("/{report_id}/pdf")
def get_report_pdf(report_id: str, session: Session = Depends(session_dep)):
    report = session.get(Report, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="report not found")
    if report.status != READY or not report.content_md:
        raise HTTPException(status_code=409, detail="report not ready")
    pdf = render_report_pdf(report.content_md, report.year, report.quarter)
    filename = f"policy-watch-{report.year}-Q{report.quarter}.pdf"
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
