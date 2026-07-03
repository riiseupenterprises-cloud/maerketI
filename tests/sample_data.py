"""Synthetic fetch_all() output for offline testing (no network needed)."""

import datetime as dt
from fetchers.market_data import INSTRUMENTS

TODAY = dt.date.today().isoformat()
WEEK_AGO = (dt.date.today() - dt.timedelta(days=5)).isoformat()
MONTH_AGO = (dt.date.today() - dt.timedelta(days=30)).isoformat()
QUARTER_AGO = (dt.date.today() - dt.timedelta(days=91)).isoformat()
YEAR_AGO = (dt.date.today() - dt.timedelta(days=365)).isoformat()

BASE_PRICES = {
    "nifty50": 23098.0,
    "sensex": 75800.0,
    "india_vix": 13.5,
    "us_vix": 15.4,
    "sp500": 6050.0,
    "nasdaq": 19800.0,
    "dow": 49918.78,
    "gold": 4467.30,
    "silver": 72.89,
    "crude": 93.13,
    "usdinr": 95.655,
    "us10y": 4.477,
}


def _changes(price):
    return {
        "1d": {"label": "1 Day", "from_date": TODAY, "from_price": price * 1.005, "abs_change": price - price * 1.005, "pct_change": -0.5},
        "5d": {"label": "5 Day", "from_date": WEEK_AGO, "from_price": price * 1.012, "abs_change": price - price * 1.012, "pct_change": -1.2},
        "1mo": {"label": "1 Month", "from_date": MONTH_AGO, "from_price": price * 0.98, "abs_change": price - price * 0.98, "pct_change": 2.0},
        "3mo": {"label": "1 Quarter", "from_date": QUARTER_AGO, "from_price": price * 0.95, "abs_change": price - price * 0.95, "pct_change": 5.0},
        "1y": {"label": "1 Year", "from_date": YEAR_AGO, "from_price": price * 0.90, "abs_change": price - price * 0.90, "pct_change": 10.0},
    }


def fake_fetch_all():
    data = {}
    for key, spec in INSTRUMENTS.items():
        price = BASE_PRICES[key]
        data[key] = {
            "key": key,
            "label": spec["label"],
            "ticker": spec["ticker"],
            "group": spec["group"],
            "error": None,
            "as_of": TODAY,
            "price": price,
            "changes": _changes(price),
        }
    return data
