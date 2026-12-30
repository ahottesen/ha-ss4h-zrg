"""Tests for the rain maths. These need no Home Assistant instance."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest

from custom_components.ss4h_zrg.rain import RainCounter, depth_per_tip_mm

T0 = datetime(2026, 6, 1, 10, 0, tzinfo=UTC)
TODAY = date(2026, 6, 1)


def test_default_calibration_matches_the_page() -> None:
    # The SS4H page gives 0.52615 mm for 5 ml and r = 55 mm (it rounds k).
    assert depth_per_tip_mm(5.0, 55.0) == pytest.approx(0.52615, abs=1e-4)


def test_measured_calibration_of_4_9_ml() -> None:
    assert depth_per_tip_mm(4.9, 55.0) == pytest.approx(0.5156, abs=1e-4)


@pytest.mark.parametrize(("ml", "radius"), [(0, 55.0), (-1, 55.0), (5.0, 0)])
def test_rejects_non_positive_values(ml: float, radius: float) -> None:
    with pytest.raises(ValueError):
        depth_per_tip_mm(ml, radius)


def test_tips_accumulate_into_totals() -> None:
    counter = RainCounter(mm_per_tip=0.5)
    for minute in range(3):
        counter.add_tip(T0 + timedelta(minutes=minute), TODAY)

    assert counter.total_tips == 3
    assert counter.total_mm == pytest.approx(1.5)
    assert counter.today_mm(TODAY) == pytest.approx(1.5)


def test_new_day_resets_today_but_not_total() -> None:
    counter = RainCounter(mm_per_tip=0.5)
    counter.add_tip(T0, TODAY)

    tomorrow = TODAY + timedelta(days=1)
    counter.refresh(T0 + timedelta(hours=14), tomorrow)

    assert counter.today_mm(tomorrow) == 0
    assert counter.total_mm == pytest.approx(0.5)


def test_last_hour_only_counts_recent_tips() -> None:
    counter = RainCounter(mm_per_tip=1.0)
    counter.add_tip(T0, TODAY)  # 10:00
    counter.add_tip(T0 + timedelta(minutes=30), TODAY)  # 10:30

    assert counter.last_hour_mm(T0 + timedelta(minutes=59)) == pytest.approx(2.0)
    assert counter.last_hour_mm(T0 + timedelta(minutes=61)) == pytest.approx(1.0)

    counter.refresh(T0 + timedelta(minutes=61), TODAY)
    assert len(counter.recent) == 1


def test_round_trip_through_storage_format() -> None:
    counter = RainCounter(mm_per_tip=0.5)
    counter.add_tip(T0, TODAY)

    restored = RainCounter.from_dict(counter.to_dict(), mm_per_tip=0.5)

    assert restored.to_dict() == counter.to_dict()
    assert restored.total_tips == 1


def test_empty_storage_gives_a_fresh_counter() -> None:
    counter = RainCounter.from_dict(None, mm_per_tip=0.5)

    assert counter.total_tips == 0
    assert counter.total_mm == 0
