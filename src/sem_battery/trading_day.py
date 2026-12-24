"""Time rules of the Irish day-ahead market.

A trading day D runs from 23:00 Irish time on D-1 to 23:00 Irish time on D.
Timestamps are timezone-aware UTC and mark the start of a period.
"""

from datetime import date, timedelta

import numpy as np
import pandas as pd

IRISH_TZ = "Europe/Dublin"

# The day-ahead auction moved from hourly to half-hourly periods on this trading day.
FIRST_HALF_HOURLY_DAY = date(2025, 10, 1)


def trading_days(timestamps: pd.DatetimeIndex) -> np.ndarray:
    """Return the trading day (a `date`) of each timezone-aware timestamp."""
    # Irish clocks change at 01:00 or 02:00, never near 23:00, so adding one hour is always safe.
    return (timestamps.tz_convert(IRISH_TZ) + pd.Timedelta(hours=1)).date


def trading_day_bounds(day: date) -> tuple[pd.Timestamp, pd.Timestamp]:
    """Return the start (included) and end (excluded) of a trading day, in UTC."""
    return _irish_time_in_utc(day - timedelta(days=1), 23), _irish_time_in_utc(day, 23)


def expected_periods(day: date) -> pd.DatetimeIndex:
    """Return the UTC start time of every period a complete trading day should have."""
    start, end = trading_day_bounds(day)
    freq = "30min" if day >= FIRST_HALF_HOURLY_DAY else "60min"
    # Stepping in UTC gives the short and long clock-change days without special cases.
    return pd.date_range(start, end, freq=freq, inclusive="left")


def gate_closure(day: date) -> pd.Timestamp:
    """Return when the day-ahead auction for a trading day closes (11:00 Irish on D-1), in UTC."""
    return _irish_time_in_utc(day - timedelta(days=1), 11)


def _irish_time_in_utc(day: date, hour: int) -> pd.Timestamp:
    return pd.Timestamp(
        year=day.year, month=day.month, day=day.day, hour=hour, tz=IRISH_TZ
    ).tz_convert("UTC")
