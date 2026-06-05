"""Read and write the Excel tracker.

Safety model: by default we copy the live tracker into output/ and only ever modify the copy.
New rows are written into the pre-styled template rows (the tracker ships with Entry # 1..99
pre-filled), keying off the last non-empty Publication Title so existing entries are never
overwritten. The Entry # is set explicitly to continue the sequence.
"""

from __future__ import annotations

import shutil
from datetime import date
from pathlib import Path
from typing import List

import openpyxl

from .models import TrackerRow

MONTH_TABS = {
    1: "January", 2: "February", 3: "March", 4: "April", 5: "May", 6: "June",
    7: "July", 8: "August", 9: "September", 10: "October", 11: "November", 12: "December",
}

TITLE_COL = 5  # "Publication Title"


def humanize_date(value: str | date | None) -> str:
    """Render an ISO date (or date) as e.g. '2nd June', matching tracker style."""
    if not value:
        return ""
    if isinstance(value, str):
        try:
            value = date.fromisoformat(value)
        except ValueError:
            return value  # already human-formatted; leave as-is
    day = value.day
    suffix = "th" if 11 <= day <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
    return f"{day}{suffix} {value.strftime('%B')}"


class Tracker:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.wb = openpyxl.load_workbook(self.path)

    @classmethod
    def _copy_dest(cls, source: Path, output_dir: Path) -> Path:
        return output_dir / f"{source.stem} (auto){source.suffix}"

    @classmethod
    def open_copy(cls, source: Path, output_dir: Path) -> "Tracker":
        """Copy the live tracker into output_dir (overwriting) and open the copy."""
        output_dir.mkdir(parents=True, exist_ok=True)
        dest = cls._copy_dest(source, output_dir)
        shutil.copy2(source, dest)
        return cls(dest)

    @classmethod
    def open_or_copy(cls, source: Path, output_dir: Path) -> "Tracker":
        """Open the existing working copy if present (so successive appends accumulate),
        otherwise create it from the source. Used by the publish-one-at-a-time flow."""
        output_dir.mkdir(parents=True, exist_ok=True)
        dest = cls._copy_dest(source, output_dir)
        if not dest.exists():
            shutil.copy2(source, dest)
        return cls(dest)

    def _sheet(self, month: int):
        tab = MONTH_TABS[month]
        if tab not in self.wb.sheetnames:
            raise KeyError(f"month tab '{tab}' not found in tracker")
        return self.wb[tab]

    def last_used_row(self, month: int) -> int:
        ws = self._sheet(month)
        last = 1  # header row
        for r in range(2, ws.max_row + 1):
            if str(ws.cell(r, TITLE_COL).value or "").strip():
                last = r
        return last

    def existing_count(self, month: int) -> int:
        return self.last_used_row(month) - 1

    def append_rows(self, month: int, rows: List[TrackerRow], logged: date | None = None) -> int:
        """Append enriched rows to the month tab. Returns the number written."""
        ws = self._sheet(month)
        next_row = self.last_used_row(month) + 1
        start_number = self.existing_count(month) + 1
        logged = logged or date.today()

        for i, row in enumerate(rows):
            row.entry_number = start_number + i
            row.date_logged = humanize_date(logged)
            row.publication.date_published = humanize_date(row.publication.date_published)
            for col, value in enumerate(row.to_cells(), start=1):
                ws.cell(next_row, col).value = value
            next_row += 1
        return len(rows)

    def update_trend_tracker(self, entries) -> int:
        """Recompute the Trend Tracker tab from published entries: one row per sub-theme with
        2+ items. The Dashboard tab updates itself via its COUNTA/COUNTIF formulas, which are
        preserved on save. `entries` are duck-typed (need sub_theme, primary_theme, month,
        title). Returns the number of trend rows written."""
        if "Trend Tracker" not in self.wb.sheetnames:
            return 0
        from collections import Counter, defaultdict

        groups: dict[str, list] = defaultdict(list)
        for e in entries:
            if getattr(e, "sub_theme", None):
                groups[e.sub_theme].append(e)
        trends = {k: v for k, v in groups.items() if len(v) >= 2}

        ws = self.wb["Trend Tracker"]
        # Clear existing data rows (keep the header row).
        for r in range(2, ws.max_row + 1):
            for c in range(1, 10):
                ws.cell(r, c).value = None

        today = humanize_date(date.today())
        row = 2
        for i, (sub_theme, items) in enumerate(sorted(trends.items()), start=1):
            primary = Counter(getattr(e, "primary_theme", "") for e in items).most_common(1)[0][0]
            months = sorted(getattr(e, "month", "") for e in items if getattr(e, "month", ""))
            first = months[0] if months else ""
            first_name = MONTH_TABS.get(int(first.split("-")[1]), first) if first else ""
            titles = "; ".join(getattr(e, "title", "")[:50] for e in items[:3])
            status = "Active" if len(items) >= 3 else "Emerging"
            values = [
                i, sub_theme, primary, sub_theme, first_name, titles, status,
                f"{len(items)} published items tagged '{sub_theme}'.", today,
            ]
            for c, v in enumerate(values, start=1):
                ws.cell(row, c).value = v
            row += 1
        return len(trends)

    def save(self) -> Path:
        self.wb.save(self.path)
        return self.path
