from __future__ import annotations

from datetime import date
from io import BytesIO

from flask import Blueprint, Response, render_template, request
from flask_login import current_user, login_required

from app.services.money import CURRENCIES
from app.services.report_service import analytics_summary, filtered_transactions, summary_csv, transactions_csv


reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


def _date_arg(name: str, default: date) -> date:
    raw = request.args.get(name)
    try:
        return date.fromisoformat(raw) if raw else default
    except ValueError:
        return default


def _analytics_inputs() -> tuple[str, date, date]:
    today = date.today()
    start = _date_arg("date_from", today.replace(day=1))
    end = _date_arg("date_to", today)
    if start > end:
        start, end = end, start
    currency = request.args.get("currency") if request.args.get("currency") in CURRENCIES else current_user.preferred_currency
    return currency, start, end


@reports_bp.get("/analytics")
@login_required
def analytics():
    currency, start, end = _analytics_inputs()
    summary = analytics_summary(current_user, currency, start, end)
    return render_template("reports/analytics.html", summary=summary, currency=currency, start=start, end=end, currencies=CURRENCIES)


@reports_bp.get("/transactions.csv")
@login_required
def export_transactions():
    filters = {
        "q": request.args.get("q", ""),
        "type": request.args.get("type", ""),
        "currency": request.args.get("currency", ""),
        "category_id": request.args.get("category", type=int),
        "date_from": _date_arg("date_from", None) if request.args.get("date_from") else None,
        "date_to": _date_arg("date_to", None) if request.args.get("date_to") else None,
        "sort": request.args.get("sort", "newest"),
    }
    return Response(transactions_csv(filtered_transactions(current_user, filters)), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=transactions.csv"})


@reports_bp.get("/summary.csv")
@login_required
def export_summary():
    currency, start, end = _analytics_inputs()
    return Response(summary_csv(currency, start, end, analytics_summary(current_user, currency, start, end)), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=financial-summary.csv"})
