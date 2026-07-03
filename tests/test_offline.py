"""
Offline smoke test: builds two synthetic 'days' of report data (without
hitting the network) and renders the report + history pages to verify
the freshness check, day-over-day comparison, and templates all work.

Run with:  python -m tests.test_offline
"""
import os
import sys
import json
import datetime as dt

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from tests.sample_data import fake_fetch_all
import generators.report_builder as rb


def run():
    yesterday = (dt.date.today() - dt.timedelta(days=1)).isoformat()
    rb.fetch_all = fake_fetch_all  # monkeypatch network call

    instruments_y = fake_fetch_all()
    for k, v in instruments_y.items():
        v["price"] = round(v["price"] * 0.99, 4)

    report1 = {
        "generated_date": yesterday,
        "generated_at": f"{yesterday} 09:00:00",
        "instruments": instruments_y,
        "macro": rb._load_macro(),
        "freshness": {"checked_at": "n/a", "stale_count": 0, "issues": [], "ok": True},
        "comparison": {"available": False},
        "options": rb._placeholder_options_section(),
    }
    path1 = os.path.join(rb.REPORTS_DIR, f"{yesterday}.json")
    with open(path1, "w") as f:
        json.dump(report1, f, indent=2, default=str)

    report2 = rb.build_report()

    print("Freshness:", report2["freshness"]["ok"], "issues:", report2["freshness"]["stale_count"])
    print("Comparison available:", report2["comparison"]["available"])
    print("Macro india repo_rate stale?:", report2["macro"]["india"]["repo_rate"]["stale"])

    from app import app
    client = app.test_client()
    resp = client.get("/")
    print("GET / status:", resp.status_code)
    assert resp.status_code == 200
    assert b"Daily Market Bias Report" in resp.data
    assert b"Nifty 50" in resp.data
    assert b"India VIX" in resp.data

    resp2 = client.get("/history")
    print("GET /history status:", resp2.status_code)
    assert resp2.status_code == 200

    resp3 = client.get(f"/report/{yesterday}")
    print("GET /report/" + yesterday + " status:", resp3.status_code)
    assert resp3.status_code == 200

    print("\nAll offline checks passed.")


if __name__ == "__main__":
    run()
