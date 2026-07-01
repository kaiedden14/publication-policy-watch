"""Branded PDF rendering of a quarterly report (markdown subset -> ReportLab flowables).

Handles the subset our synthesiser emits: # / ## / ### headings, paragraphs, '- ' bullets,
**bold**, and [text](url) links inline. Pure Python (ReportLab) - no system dependencies.
"""

from __future__ import annotations

import io
import re

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    ListFlowable,
    ListItem,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)

BRAND_ORANGE = colors.HexColor("#F47920")
NAVY = colors.HexColor("#0B1E3F")
SLATE = colors.HexColor("#334155")


def _styles():
    base = getSampleStyleSheet()
    s = {
        "title": ParagraphStyle("t", parent=base["Title"], textColor=NAVY, fontSize=22,
                                spaceAfter=4, leading=26),
        "h2": ParagraphStyle("h2", parent=base["Heading2"], textColor=NAVY, fontSize=14,
                             spaceBefore=14, spaceAfter=6, leading=18),
        "h3": ParagraphStyle("h3", parent=base["Heading3"], textColor=SLATE, fontSize=11.5,
                             spaceBefore=8, spaceAfter=3, leading=15),
        "body": ParagraphStyle("b", parent=base["BodyText"], fontSize=10, leading=15,
                               alignment=TA_LEFT, textColor=colors.HexColor("#1f2937"),
                               spaceAfter=6),
        "bullet": ParagraphStyle("bl", parent=base["BodyText"], fontSize=10, leading=15,
                                 textColor=colors.HexColor("#1f2937")),
        "kicker": ParagraphStyle("k", parent=base["BodyText"], fontSize=9, leading=12,
                                 textColor=BRAND_ORANGE, spaceAfter=2),
    }
    return s


def _inline(text: str) -> str:
    """Markdown bold + [text](url) links, escaping angle brackets for ReportLab's mini-HTML."""
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    # [name](url) -> underlined, brand-coloured hyperlink
    text = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        r'<a href="\2" color="#F47920"><u>\1</u></a>',
        text,
    )
    return text


def render_report_pdf(content_md: str, year: int, quarter: int) -> bytes:
    st = _styles()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=18 * mm,
        title=f"Q{quarter} {year} Policy & Regulation Watch",
    )
    flow = [
        Paragraph("FINTECH WEST &middot; PUBLICATION &amp; POLICY WATCH", st["kicker"]),
        Paragraph(f"Q{quarter} {year} Policy &amp; Regulation Watch", st["title"]),
        HRFlowable(width="100%", thickness=2, color=BRAND_ORANGE, spaceBefore=4, spaceAfter=12),
    ]

    bullets: list = []

    def flush_bullets():
        if bullets:
            flow.append(ListFlowable(
                [ListItem(Paragraph(b, st["bullet"]), leftIndent=6) for b in bullets],
                bulletColor=BRAND_ORANGE, bulletType="bullet", start="•", leftIndent=12,
            ))
            flow.append(Spacer(1, 4))
            bullets.clear()

    for raw in content_md.splitlines():
        line = raw.rstrip()
        if not line.strip():
            flush_bullets()
            continue
        if line.startswith("# "):
            flush_bullets()  # report title already rendered; treat as h2
            flow.append(Paragraph(_inline(line[2:]), st["h2"]))
        elif line.startswith("### "):
            flush_bullets()
            flow.append(Paragraph(_inline(line[4:]), st["h3"]))
        elif line.startswith("## "):
            flush_bullets()
            flow.append(Paragraph(_inline(line[3:]), st["h2"]))
        elif line.lstrip().startswith(("- ", "* ")):
            bullets.append(_inline(line.lstrip()[2:]))
        else:
            flush_bullets()
            flow.append(Paragraph(_inline(line), st["body"]))
    flush_bullets()

    doc.build(flow)
    return buf.getvalue()
