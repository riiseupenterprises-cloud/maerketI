"""
Market data fetcher using yfinance.

Pulls current price + change over several look-back windows
(1 day, 5 days, 1 month, 1 quarter, 1 year) for a fixed set of
instruments: Indian & US indices, VIX indices, commodities, FX, yields.
"""

import datetime as dt
import yfinance as yf
import pandas as pd

# ---------------------------------------------------------------------------
# Instrument universe
# ---------------------------------------------------------------------------
INSTRUMENTS = {
    "nifty50":   {"ticker": "^NSEI",    "label": "Nifty 50",          "group": "india_index"},
    "sensex":    {"ticker": "^BSESN",   "label": "Sensex",            "group": "india_index"},
    "india_vix": {"ticker": "^INDIAVIX","label": "India VIX",         "group": "volatility"},
    "us_vix":    {"ticker": "^VIX",     "label": "US VIX (CBOE)",     "group": "volatility"},
    "sp500":     {"ticker": "^GSPC",    "label": "S&P 500",           "group": "us_index"},
    "nasdaq":    {"ticker": "^IXIC",    "label": "Nasdaq Composite",  "group": "us_index"},
    "dow":       {"ticker": "^DJI",     "label": "Dow Jones",         "group": "us_index"},
    "gold":      {"ticker": "GC=F",     "label": "Gold (USD/oz)",     "group": "commodity"},
    "silver":    {"ticker": "SI=F",     "label": "Silver (USD/oz)",   "group": "commodity"},
    "crude":     {"ticker": "CL=F",     "label": "Crude Oil WTI (USD/bbl)", "group": "commodity"},
    "usdinr":    {"ticker": "USDINR=X", "label": "USD/INR",           "group": "fx"},
    "us10y":     {"ticker": "^TNX",     "label": "US 10Y Yield (%)",  "group": "rates", "divisor": 10},
}

# Look-back windows expressed as (key, approx_calendar_days, label)
WINDOWS = [
    ("1d", 1, "1 Day"),
    ("5d", 5, "5 Day"),
    ("1mo", 30, "1 Month"),
    ("3mo", 91, "1 Quarter"),
    ("1y", 365, "1 Year"),
]


def _nearest_on_or_before(df: pd.DataFrame, target: dt.datetime):
    """Return the row with the latest index date <= target, or None."""
    eligible = df[df.index <= target]
    if eligible.empty:
        return None
    return eligible.iloc[-1]


def fetch_instrument(key: str, spec: dict) -> dict:
    """Fetch price history for one instrument and compute window changes."""
    ticker = spec["ticker"]
    divisor = spec.get("divisor", 1)

    result = {
        "key": key,
        "label": spec["label"],
        "ticker": ticker,
        "group": spec["group"],
        "error": None,
        "as_of": None,
        "price": None,
        "changes": {},
    }

    try:
        hist = yf.Ticker(ticker).history(period="2y", interval="1d", auto_adjust=False)
        if hist.empty:
            result["error"] = "No data returned"
            return result

        hist = hist.dropna(subset=["Close"])
        hist.index = hist.index.tz_localize(None)

        latest_row = hist.iloc[-1]
        latest_date = hist.index[-1].to_pydatetime()
        latest_close = latest_row["Close"] / divisor

        result["as_of"] = latest_date.strftime("%Y-%m-%d")
        result["price"] = round(float(latest_close), 4)

        for key_name, days, label in WINDOWS:
            target = latest_date - dt.timedelta(days=days)
            prior_row = _nearest_on_or_before(hist, target)
            if prior_row is None:
                result["changes"][key_name] = None
                continue
            prior_close = prior_row["Close"] / divisor
            abs_change = latest_close - prior_close
            pct_change = (abs_change / prior_close * 100) if prior_close else None
            result["changes"][key_name] = {
                "label": label,
                "from_date": hist.index[hist.index.get_loc(prior_row.name)].strftime("%Y-%m-%d"),
                "from_price": round(float(prior_close), 4),
                "abs_change": round(float(abs_change), 4),
                "pct_change": round(float(pct_change), 3) if pct_change is not None else None,
            }

    except Exception as exc:  # pragma: no cover - network/3rd party errors
        result["error"] = str(exc)

    return result


def fetch_all() -> dict:
    """Fetch all configured instruments. Returns dict keyed by instrument key."""
    data = {}
    for key, spec in INSTRUMENTS.items():
        data[key] = fetch_instrument(key, spec)
    return data


if __name__ == "__main__":
    import json
    print(json.dumps(fetch_all(), indent=2))
