"""Source connector interface.

A Source discovers candidate publications within a date window. Connectors return
lightweight `Publication` objects (metadata only); the extractor fetches full text later.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import Iterable

from ..models import Publication


class Source(ABC):
    name: str = "source"

    @abstractmethod
    def discover(self, start: date, end: date) -> Iterable[Publication]:
        """Yield candidate publications with a publication date in [start, end]."""
        raise NotImplementedError


def month_window(year: int, month: int) -> tuple[date, date]:
    """Return (first_day, last_day) for the given month."""
    start = date(year, month, 1)
    if month == 12:
        end = date(year, 12, 31)
    else:
        from datetime import timedelta

        end = date(year, month + 1, 1) - timedelta(days=1)
    return start, end
