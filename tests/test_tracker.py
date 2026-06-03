import openpyxl
from policywatch.models import TRACKER_COLUMNS, Publication, Enrichment, TrackerRow
from policywatch.tracker import Tracker, humanize_date
from datetime import date


def _make_tracker(path):
    """Build a minimal tracker resembling the real one: header, 2 titled rows,
    then template rows with Entry # pre-filled but blank titles."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "April"
    ws.append(TRACKER_COLUMNS)
    # Two real entries.
    ws.append([1, "1st April", "2nd April", "FCA", "Real One", "Guidance",
               "http://a", "Regulation & Policy", "Other", "s", "r", "High", "f", "No", ""])
    ws.append([2, "3rd April", "2nd April", "HM Treasury", "Real Two", "News Story",
               "http://b", "Regulation & Policy", "Other", "s", "r", "Low", "f", "No", ""])
    # Template rows: Entry # pre-filled, title blank.
    for n in range(3, 10):
        row = [n] + [None] * 14
        ws.append(row)
    wb.save(path)


def test_append_continues_sequence_and_no_blanks(tmp_path):
    src = tmp_path / "tracker.xlsx"
    _make_tracker(src)

    tracker = Tracker(src)
    assert tracker.existing_count(4) == 2  # two titled rows

    pub = Publication(source_org="FCA", title="New Pub", url="http://c",
                      pub_type="Consultation Paper", date_published="2026-04-15")
    enr = Enrichment("Regulation & Policy", "Digital Assets / Crypto / Web3",
                     "summary", "relevance", "High", "signal", "")
    written = tracker.append_rows(4, [TrackerRow(publication=pub, enrichment=enr)],
                                  logged=date(2026, 6, 2))
    tracker.save()

    assert written == 1
    wb = openpyxl.load_workbook(src)
    ws = wb["April"]
    # New row lands at row 4 (after the 2 real entries + header).
    assert ws.cell(4, 1).value == 3                      # Entry # continues
    assert ws.cell(4, 5).value == "New Pub"              # title
    assert ws.cell(4, 2).value == "15th April"           # humanized date_published
    assert ws.cell(4, 3).value == "2nd June"             # humanized date_logged
    # No required analytical field is blank.
    for col in (8, 9, 10, 11, 12, 13):
        assert str(ws.cell(4, col).value or "").strip()


def test_humanize_date():
    assert humanize_date("2026-04-15") == "15th April"
    assert humanize_date("2026-06-02") == "2nd June"
    assert humanize_date("2026-06-03") == "3rd June"
    assert humanize_date("already human") == "already human"
