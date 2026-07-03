# Daily Market Bias Report (Flask)

A small Flask app that generates a daily market report covering India &
US indices, India/US VIX, commodities, FX, and bond yields — with
multi-timeframe changes (1D / 5D / 1M / 1Q / 1Y), a data-freshness check,
and a day-over-day comparison against the previous report.

## What's included

- **`fetchers/market_data.py`** — pulls Nifty 50, Sensex, India VIX, US VIX,
  S&P 500, Nasdaq, Dow Jones, Gold, Silver, Crude (WTI), USD/INR, and US 10Y
  yield from Yahoo Finance (`yfinance`), with 1D/5D/1M/1Q/1Y change vs. each
  instrument's current price.
- **`config/macro_data.json`** — manually-maintained CPI / PPI / GDP / policy
  rate figures for India (RBI) and the US (Fed). Each entry has an `updated`
  date; entries older than `max_age_days` (default 45) are flagged **STALE**
  in the report. Update this file whenever new data is released.
- **`generators/report_builder.py`** — orchestrates everything:
  - fetches live data
  - runs the freshness check
  - loads the most recent previously-saved report and computes deltas
  - saves the new report to `data/reports/YYYY-MM-DD.json`
- **`templates/report.html` / `history.html`** — the report UI.
- **Options/PCR/Straddle section** — included as a placeholder card. The
  original sample report's options-chain, ATM straddle premium, and PCR
  bias scoring require a live broker feed (OpenAlgo + Zebu/Zerodha), which
  isn't wired up. Add a `fetchers/options_data.py` and populate
  `report["options"]` in `report_builder.py` when you have that connection.

## Setup

```bash
cd market_report_app
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
python app.py
```

Then open http://localhost:5000

- `/` — today's report (auto-generates if not already built today)
- `/generate` — force a fresh pull and regenerate today's report
- `/history` — list of all saved daily reports
- `/report/<YYYY-MM-DD>` — a specific saved report
- `/api/report`, `/api/report/<YYYY-MM-DD>` — JSON versions

## Daily automation

To have the report regenerate every morning before market open, schedule a
hit to `/generate` (or run `python -m generators.report_builder` directly,
which also saves the JSON). Examples:

**cron (Linux/Mac), 8:00 AM IST daily:**
```
0 8 * * * curl -s http://localhost:5000/generate > /dev/null
```

**Windows Task Scheduler:** create a daily trigger that runs
`python generators\report_builder.py` from the project folder.

## Offline test (no network required)

```bash
python -m tests.test_offline
```

This uses synthetic data (`tests/sample_data.py`) to verify the freshness
check, day-over-day comparison, and both pages render correctly — useful
since `yfinance` needs outbound internet access.

## Notes

- Data is sourced from Yahoo Finance via `yfinance` — free, no API key,
  but subject to Yahoo's usual delays (~15-20 min) and occasional outages.
- This report is informational only, not financial advice.
