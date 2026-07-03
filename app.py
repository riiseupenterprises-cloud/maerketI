"""
Daily Market Bias Report - Flask app.

Routes:
  GET  /                latest report (generates one if today's doesn't exist yet)
  GET  /report/<date>   a specific saved report (YYYY-MM-DD)
  GET  /generate        force-regenerate today's report and redirect to it
  GET  /history         list of all saved report dates
  GET  /api/report       latest report as JSON
  GET  /api/report/<date> a specific report as JSON
"""

import datetime as dt
from flask import Flask, render_template, redirect, url_for, jsonify, abort

from generators.report_builder import build_report, get_report, list_report_dates

app = Flask(__name__)


def _today():
    return dt.date.today().isoformat()


@app.route("/")
def index():
    report = get_report(_today())
    if report is None:
        report = build_report()
    return render_template("report.html", report=report, history=list_report_dates())


@app.route("/report/<date_str>")
def report_by_date(date_str):
    report = get_report(date_str)
    if report is None:
        abort(404, description=f"No report found for {date_str}")
    return render_template("report.html", report=report, history=list_report_dates())


@app.route("/generate")
def generate():
    build_report()
    return redirect(url_for("index"))


@app.route("/history")
def history():
    return render_template("history.html", history=list_report_dates())


@app.route("/api/report")
def api_latest():
    report = get_report(_today())
    if report is None:
        report = build_report()
    return jsonify(report)


@app.route("/api/report/<date_str>")
def api_report(date_str):
    report = get_report(date_str)
    if report is None:
        abort(404, description=f"No report found for {date_str}")
    return jsonify(report)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
