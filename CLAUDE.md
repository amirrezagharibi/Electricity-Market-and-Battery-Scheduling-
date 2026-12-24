# CLAUDE.md

Guidance for Claude Code when working in this repository.

## The project

An end-to-end project on the Irish Single Electricity Market (SEM):

1. **Pipeline**: download day-ahead auction prices every day and store them in a SQL database.
2. **Dashboard**: Streamlit app reading from the database (daily, weekly and monthly views).
3. **Forecasting**: next-day half-hourly price forecasts, evaluated with a rolling backtest.
4. **Battery scheduling**: an optimisation model that schedules a battery on the forecasts and
   measures profit against perfect foresight.

It is a **portfolio project** for PhD-level applied/research scientist internships
(optimisation, forecasting, energy markets). The owner is a PhD candidate in Operations Research
(stochastic programming, distributionally robust optimisation) and works on this project about
5 hours a week. So:

- Keep each change small and reviewable. One step at a time.
- Explain what changed and why in plain language. The owner reviews every diff and commits himself.
- **Never commit or push.** Leave that to the owner.
- Prefer simple, readable code over clever code. The repo is read by reviewers.

## Build order (current plan)

1. Pipeline + SQLite database (prices only) ← **current stage**
2. Daily update job (GitHub Actions)
3. Streamlit dashboard
4. Baselines + rolling backtest, then a price-only LightGBM model
5. Extra features: wind forecast, demand, gas (when data sources are sorted)
6. Probabilistic forecasts (quantile regression or conformal prediction)
7. Battery scheduling: perfect foresight → schedule on forecasts → schedule under uncertainty

## Stack

- Python 3.12+ (required by `irish-electricity-data`), pandas, SQLite (via `sqlite3`), pytest
- `irish-electricity-data` (SEMO, SEMOpx and EirGrid data)
- Later: Streamlit, LightGBM, Pyomo with the HiGHS solver (open source, so anyone can run it;
  Gurobi only as an optional extra)

## Planned layout

```
src/            pipeline, database, features, models, scheduling (importable package)
notebooks/      exploration and explanations only; no logic that the pipeline depends on
tests/          pytest
data/           local data and the SQLite file (git-ignored)
.github/workflows/  scheduled jobs
```

Logic lives in `src/`; notebooks import from it.

## Time rules (get these right everywhere)

- **Store every timestamp in UTC.** Convert to `Europe/Dublin` only for display and calendar features.
- **A trading day runs 23:00 to 23:00 Irish time.** The first period of trading day D starts at
  23:00 on D-1. `trading_day = (timestamp.tz_convert("Europe/Dublin") + 1 hour).date()`.
- Group anything "per day" (daily averages, spreads, battery cycles, forecast targets) by trading day.
  Charts by hour of day, weekday or month use Irish clock time.
- **Periods per trading day:** prices were hourly until trading day 30 Sep 2025 (24 periods;
  23 on the spring clock change, 25 in autumn) and are half-hourly from 1 Oct 2025
  (48; 46 in spring, 50 in autumn).
- **Gate closure:** the day-ahead auction for trading day D closes at **11:00 Irish time on D-1**.
  A forecasting feature may only use information known before then. The most recent usable price
  for any period of day D is the same period on D-1 (a lag of 48 half-hours). Any shorter lag is leakage.
- Forecast inputs (wind, solar, demand forecasts) must be stored with **the time they were published**,
  so we can always select what was known before gate closure.

## Data sources and known quirks

### SEMO day-ahead prices (`irish-electricity-data`)

```python
with MarketClient() as client:
    result = client.semo.get_auction_results(Auction.DAY_AHEAD, start, end)
```

- Use `MarketClient` as a context manager so connections are closed.
- `result` is a frozen Pydantic `AuctionResult` with six lists of `DataPoint(timestamp, value)`:
  `price_eur`, `price_gbp`, `ni_volumes`, `ni_net_position`, `roi_volumes`, `roi_net_position`.
  Timestamps are timezone-aware UTC.
- **SEMO keeps only about one year of reports.** Older start dates are silently ignored.
  So every download must be saved; never rely on re-downloading history.
- One request per trading day, so a year takes a few minutes.

### Look-back history (SEMOpx monthly zip → `DAM.csv`)

Day-ahead rows from SEMOpx's "Lookback_Market" workbook, Jan 2021 to Aug 2026. Known issues:

- Use the `timestamp` column (UTC, ends in `Z`). **Do not parse `DeliveryDate`**: it is
  month/day/year until 1 Mar 2024 and day/month/year from 2 Mar 2024, and a few rows near clock
  changes carry a neighbouring date. Derive all calendar columns from the timestamp.
- One duplicate row (2025-01-31 23:00 UTC).
- `ni_vols` has thousands separators in ~950 rows (`"1,006.20"`).
- The file ends part-way through the next trading day; drop the incomplete last day.
- Gaps: trading day 31 Dec 2025 plus the first hour of 1 Jan 2026, and 2 hours before 1 Apr 2026.
  SEMO data covers both.
- Overlap with SEMO data (Nov 2025 to Aug 2026) matched exactly in testing; check again on real data.
- File's own calendar columns use other conventions (`dow` Sunday = 0, non-ISO `week`,
  fractional `doy` in Feb 2024). Ignore them.

Combining rule: SEMO data wins where both have a price; keep a `source` column.

### EirGrid actuals (wind, solar, demand)

- `get_outturn` uses only the **date** of `start`/`end` and returns whole days (Irish time).
- Requests longer than about 7 days return **empty** wind and solar. Single-day demand requests are
  sometimes empty while ranges work. Request **one variable per call, in 7-day chunks**, with
  `region=Region.ALL`, and retry short chunks day by day.
- Solar history is shorter than wind (not available for Nov 2024 / Jan 2025; available from late 2025).
- 15-minute data: average to 30 minutes (MW is a rate, so mean, not sum).
- These are actuals: only usable as features with a lag of at least one day.

### Wind forecast (unresolved)

- `client.semo.get_wind_forecast(start, end)` filters files by **publish time** (from the file name),
  not by the period forecast. It returned nothing in the owner's tests, even for a whole day.
- Alternatives: SEMO report **BM-012** (every version of EirGrid's wind forecast), or ENTSO-E.

### ENTSO-E (pending API key)

- Bidding zone `IE_SEM` in `entsoe-py`. Has day-ahead prices, load forecast, wind/solar forecasts
  and actual generation, with several years of history.
- Check what time each forecast is published for Ireland before using it as a feature.
- The key goes in the environment variable `ENTSOE_API_KEY` (or a GitHub Actions secret).
  **Never write keys in code, notebooks or commits.**

### Gas

- Not in `irish-electricity-data`. Candidates: TTF via `yfinance` (unofficial, may break) or
  National Gas System Average Price (official). Use the last price known before gate closure.

## Database (first version)

SQLite file in `data/` (git-ignored).

- `prices`: `timestamp_utc` (TEXT, ISO 8601, primary key), `trading_day` (TEXT, YYYY-MM-DD),
  `price_eur_mwh` (REAL), `source` (TEXT: `lookback` or `semo`), `ingested_at` (TEXT, UTC).
- `ingestion_log`: one row per run: start/end time, trading days requested, rows added,
  whether checks passed, error message if any.

Rules:
- Inserts are idempotent ("insert or replace" on the primary key): running an update twice adds nothing.
- The daily update fetches only trading days after the newest one stored, up to yesterday.
- After each run, check: no duplicate timestamps, no gaps, correct periods per trading day
  (allowing for clock changes and the Oct 2025 switch). Log failures; don't silently continue.

## Evaluation conventions

- Errors in €/MWh: MAE and RMSE. Avoid MAPE (prices can be zero or negative).
- Always compare with baselines: same period yesterday, same period last week.
- Rolling (walk-forward) backtest; never train on data after the forecast's gate closure.
- Negative prices are real; never clip or drop them.

## Code style

- Type hints and short docstrings on public functions.
- Small functions that each do one thing; tests for the time logic and data checks.
- Comments say *why*, not *what*.
- Don't add dependencies without saying so.
