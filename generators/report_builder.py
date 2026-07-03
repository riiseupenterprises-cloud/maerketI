"""
Builds the daily market report:
  - fetches live instrument data
  - runs a data-freshness check
  - loads macro config (CPI/PPI/GDP/rates)
  - loads the previous saved report and computes day-over-day deltas
  - saves the new report as JSON for future comparisons
"""

import os
import json
import datetime as dt

from fetchers.market_data import fetch_all

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTS_DIR = os.path.join(BASE_DIR, "data", "reports")
MACRO_PATH = os.path.join(BASE_DIR, "config", "macro_data.json")

os.makedirs(REPORTS_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _load_macro():
    with open(MACRO_PATH, "r") as f:
        macro = json.load(f)

    max_age = dt.timedelta(days=macro.get("max_age_days", 45))
    today = dt.date.today()

    for region in ("india", "us"):
        for k, entry in macro.get(region, {}).items():
            if not isinstance(entry, dict) or "updated" not in entry:
                continue
            try:
                updated = dt.date.fromisoformat(entry["updated"])
                entry["stale"] = (today - updated) > max_age
                entry["age_days"] = (today - updated).days
            except ValueError:
                entry["stale"] = None
                entry["age_days"] = None
    return macro


def _list_saved_reports():
    files = [f for f in os.listdir(REPORTS_DIR) if f.endswith(".json")]
    return sorted(files)  # filenames are YYYY-MM-DD.json -> lexical sort == date sort


def _load_previous_report(exclude_date: str):
    """Return the most recently saved report that isn't for `exclude_date`."""
    for fname in reversed(_list_saved_reports()):
        if fname[:-5] == exclude_date:
            continue
        with open(os.path.join(REPORTS_DIR, fname), "r") as f:
            return fname[:-5], json.load(f)
    return None, None


def _freshness_check(instruments: dict) -> dict:
    """Flag instruments whose latest data point is more than 1 trading day stale."""
    today = dt.date.today()
    issues = []
    for key, data in instruments.items():
        if data.get("error"):
            issues.append({"key": key, "label": data["label"], "reason": data["error"]})
            continue
        as_of = data.get("as_of")
        if not as_of:
            issues.append({"key": key, "label": data["label"], "reason": "No 'as_of' date"})
            continue
        as_of_date = dt.date.fromisoformat(as_of)
        age_days = (today - as_of_date).days
        # Allow up to 4 days (covers weekends + 1-day exchange lag)
        if age_days > 4:
            issues.append({
                "key": key,
                "label": data["label"],
                "reason": f"Latest data is from {as_of} ({age_days} days old)",
            })
    return {
        "checked_at": dt.datetime.now().isoformat(timespec="seconds"),
        "stale_count": len(issues),
        "issues": issues,
        "ok": len(issues) == 0,
    }


def _compare_with_previous(instruments: dict, previous: dict | None) -> dict:
    """Compute day-over-day price deltas vs the previously saved report."""
    if not previous:
        return {"available": False}

    prev_instruments = previous.get("instruments", {})
    comparison = {"available": True, "previous_date": previous.get("generated_date"), "rows": {}}

    for key, data in instruments.items():
        prev = prev_instruments.get(key)
        if not prev or data.get("price") is None or prev.get("price") is None:
            comparison["rows"][key] = None
            continue
        delta = data["price"] - prev["price"]
        pct = (delta / prev["price"] * 100) if prev["price"] else None
        comparison["rows"][key] = {
            "previous_price": prev["price"],
            "previous_as_of": prev.get("as_of"),
            "current_price": data["price"],
            "abs_change": round(delta, 4),
            "pct_change": round(pct, 3) if pct is not None else None,
        }
    return comparison


# ---------------------------------------------------------------------------
# Placeholder sections (require broker / OpenAlgo integration, not wired up)
# ---------------------------------------------------------------------------
def _placeholder_options_section():
    return {
        "available": False,
        "note": (
            "Options chain, ATM straddle premium, PCR (OI/Volume) and weekly bias "
            "scoring require a live broker feed (e.g. OpenAlgo + Zebu/Zerodha). "
            "Wire up fetchers/options_data.py and populate this section once that "
            "connection is available."
        ),
        "straddle_premium": None,
        "pcr_oi": None,
        "pcr_volume": None,
        "weekly_bias": None,
        "confidence_score": None,
    }


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------
def build_report() -> dict:
    now = dt.datetime.now()
    today_str = now.strftime("%Y-%m-%d")

    instruments = fetch_all()
    macro = _load_macro()
    freshness = _freshness_check(instruments)
    prev_date, previous_report = _load_previous_report(exclude_date=today_str)
    comparison = _compare_with_previous(instruments, previous_report)
    options_section = _placeholder_options_section()

    report = {
        "generated_date": today_str,
        "generated_at": now.strftime("%Y-%m-%d %H:%M:%S"),
        "instruments": instruments,
        "macro": macro,
        "freshness": freshness,
        "comparison": comparison,
        "options": options_section,
    }

    # Persist for tomorrow's comparison
    out_path = os.path.join(REPORTS_DIR, f"{today_str}.json")
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2, default=str)

    return report


def get_report(date_str: str | None = None) -> dict | None:
    """Load a previously saved report (today's by default)."""
    date_str = date_str or dt.date.today().isoformat()
    path = os.path.join(REPORTS_DIR, f"{date_str}.json")
    if not os.path.exists(path):
        return None
    with open(path, "r") as f:
        return json.load(f)


def list_report_dates() -> list[str]:
    return [f[:-5] for f in _list_saved_reports()]


if __name__ == "__main__":
    r = build_report()
    print(json.dumps(r["freshness"], indent=2))
    print(json.dumps(r["comparison"], indent=2))
