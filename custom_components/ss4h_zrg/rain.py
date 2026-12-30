"""Rain accounting for the SS4H-ZRG tipping bucket.

Nothing in this module imports Home Assistant, so the maths can be tested alone.
"""

from __future__ import annotations

import math
from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any

HOUR = timedelta(hours=1)


def depth_per_tip_mm(calibrated_ml: float, funnel_radius_mm: float) -> float:
    """Return the rain depth in mm that one bucket tip stands for.

    The bucket tips when `calibrated_ml` of water has been poured in. That
    volume is spread over the funnel inlet, so depth = volume / area, with
    1 ml = 1000 mm³ and area = π·r² in mm².
    """
    if calibrated_ml <= 0:
        raise ValueError("calibrated_ml must be positive")
    if funnel_radius_mm <= 0:
        raise ValueError("funnel_radius_mm must be positive")
    area_mm2 = math.pi * funnel_radius_mm**2
    return calibrated_ml * 1000.0 / area_mm2


@dataclass
class RainCounter:
    """Turns bucket tips into totals, today's amount and the last hour."""

    mm_per_tip: float
    total_tips: int = 0
    total_mm: float = 0.0
    day: date | None = None
    day_mm: float = 0.0
    recent: deque[tuple[datetime, float]] = field(default_factory=deque)

    def add_tip(self, now: datetime, today: date) -> None:
        """Record one tip that happened at `now`, on local date `today`."""
        self._roll_day(today)
        self.total_tips += 1
        self.total_mm += self.mm_per_tip
        self.day_mm += self.mm_per_tip
        self.recent.append((now, self.mm_per_tip))
        self._prune(now)

    def refresh(self, now: datetime, today: date) -> None:
        """Roll over to a new day and drop old tips, without a new tip."""
        self._roll_day(today)
        self._prune(now)

    def today_mm(self, today: date) -> float:
        """Rain since local midnight."""
        return self.day_mm if self.day == today else 0.0

    def last_hour_mm(self, now: datetime) -> float:
        """Rain during the hour up to `now`."""
        cutoff = now - HOUR
        return sum(mm for stamp, mm in self.recent if stamp > cutoff)

    def _roll_day(self, today: date) -> None:
        if self.day != today:
            self.day = today
            self.day_mm = 0.0

    def _prune(self, now: datetime) -> None:
        cutoff = now - HOUR
        while self.recent and self.recent[0][0] <= cutoff:
            self.recent.popleft()

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable copy of the state worth keeping."""
        return {
            "total_tips": self.total_tips,
            "total_mm": self.total_mm,
            "day": self.day.isoformat() if self.day else None,
            "day_mm": self.day_mm,
            "recent": [[stamp.isoformat(), mm] for stamp, mm in self.recent],
        }

    @classmethod
    def from_dict(
        cls, data: Mapping[str, Any] | None, mm_per_tip: float
    ) -> RainCounter:
        """Rebuild a counter from `to_dict` output. No data gives a new counter."""
        counter = cls(mm_per_tip=mm_per_tip)
        if not data:
            return counter
        counter.total_tips = int(data.get("total_tips", 0))
        counter.total_mm = float(data.get("total_mm", 0.0))
        if data.get("day"):
            counter.day = date.fromisoformat(data["day"])
        counter.day_mm = float(data.get("day_mm", 0.0))
        counter.recent = deque(
            (datetime.fromisoformat(stamp), float(mm))
            for stamp, mm in data.get("recent", [])
        )
        return counter
