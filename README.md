# Irish day-ahead electricity prices: from data to decisions

An end-to-end project on the Irish Single Electricity Market (SEM): it collects day-ahead
auction prices every day, stores them in a SQL database, shows them on a dashboard,
forecasts the next day's prices, and uses those forecasts to schedule a battery.

> **Status:** in progress. See [Roadmap](#roadmap).

## Why

Day-ahead prices in Ireland swing widely within a day, driven by wind, demand and gas.
A battery earns money by charging when prices are low and discharging when they are high,
so its profit depends on how well it can anticipate tomorrow's prices. This project asks
two questions:

1. How accurately can tomorrow's half-hourly prices be forecast, using only information
   available before the auction closes at 11:00 the day before?
2. How much of that accuracy turns into battery profit, compared with perfect foresight?

## How it works

1. **Pipeline:** downloads SEMO day-ahead results daily and backfills history from 2021
   (SEMO's own API keeps only about a year). Handles the 23:00–23:00 trading day,
   clock changes, and the October 2025 switch from hourly to half-hourly prices.
2. **Database:** cleaned prices in SQLite, updated by a scheduled job with data checks
   (no gaps, no duplicates, correct periods per day).
3. **Dashboard:** daily, weekly and monthly views of prices and spreads.
4. **Forecasting:** baselines, gradient-boosted models and probabilistic forecasts,
   evaluated with a rolling backtest and no information from after the auction.
5. **Battery scheduling:** an optimisation model that schedules a battery on the
   forecasts, compared with perfect foresight and simple rules.

## Roadmap

- [x] Data collection and exploratory analysis
- [x] Cleaning and combining historical data (2021 onwards)
- [ ] SQL database and daily update job
- [ ] Dashboard
- [ ] Forecasting models and backtest
- [ ] Probabilistic forecasts
- [ ] Battery scheduling

## Repository layout

```
src/        pipeline, database, features, models and scheduling code
notebooks/  exploratory analysis
tests/      tests
data/       local data and database (not committed)
```

## Getting started

```bash
git clone https://github.com/amirrezagharibi/Electricity-Market-and-Battery-Scheduling-.git
cd Electricity-Market-and-Battery-Scheduling-
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Instructions for building the database and running the dashboard will be added as each stage is finished.

## Data sources

- **SEMO** day-ahead auction results, via the
  [`irish-electricity-data`](https://pypi.org/project/irish-electricity-data/) library
- **SEMOpx** monthly look-back market data, for history before SEMO's one-year limit
- Planned: EirGrid (wind, solar, demand), ENTSO-E Transparency Platform, and a gas price series

This project is independent and not affiliated with or endorsed by SEMO, SEMOpx, EirGrid or SONI.
Data remains subject to each provider's terms of use.

## License

MIT
