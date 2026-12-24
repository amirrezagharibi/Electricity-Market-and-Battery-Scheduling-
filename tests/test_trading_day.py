from datetime import date

import pandas as pd
import pytest

from sem_battery.trading_day import (
    expected_periods,
    gate_closure,
    trading_day_bounds,
    trading_days,
)


def utc(text: str) -> pd.Timestamp:
    return pd.Timestamp(text, tz="UTC")


@pytest.mark.parametrize(
    ("timestamp", "expected"),
    [
        ("2026-01-14 22:30", date(2026, 1, 14)),  # winter: Irish time equals UTC
        ("2026-01-14 23:00", date(2026, 1, 15)),
        ("2026-07-14 21:30", date(2026, 7, 14)),  # summer: Irish time is UTC + 1
        ("2026-07-14 22:00", date(2026, 7, 15)),
        ("2025-12-31 23:00", date(2026, 1, 1)),
    ],
)
def test_trading_day_changes_at_23_irish_time(timestamp, expected):
    assert list(trading_days(pd.DatetimeIndex([utc(timestamp)]))) == [expected]


def test_timestamps_without_timezone_are_rejected():
    with pytest.raises(TypeError):
        trading_days(pd.DatetimeIndex(["2026-01-14 22:30"]))


@pytest.mark.parametrize(
    ("day", "periods"),
    [
        (date(2025, 3, 30), 23),  # hourly, clocks go forward
        (date(2024, 10, 27), 25),  # hourly, clocks go back
        (date(2025, 9, 30), 24),  # last hourly day
        (date(2025, 10, 1), 48),  # first half-hourly day
        (date(2025, 10, 26), 50),  # half-hourly, clocks go back
        (date(2026, 3, 29), 46),  # half-hourly, clocks go forward
    ],
)
def test_number_of_periods(day, periods):
    assert len(expected_periods(day)) == periods


@pytest.mark.parametrize("day", [date(2026, 1, 15), date(2026, 3, 29), date(2025, 10, 26)])
def test_expected_periods_all_belong_to_their_trading_day(day):
    assert set(trading_days(expected_periods(day))) == {day}


def test_bounds_on_a_clock_change_day():
    # Starts in winter time (23:00 UTC) and ends in summer time (22:00 UTC).
    assert trading_day_bounds(date(2026, 3, 29)) == (
        utc("2026-03-28 23:00"),
        utc("2026-03-29 22:00"),
    )


def test_gate_closure_is_11_irish_time_the_day_before():
    assert gate_closure(date(2026, 1, 15)) == utc("2026-01-14 11:00")
    assert gate_closure(date(2026, 7, 15)) == utc("2026-07-14 10:00")
