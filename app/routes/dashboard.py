from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user, login_required

from app.services.finance_service import dashboard_summary, expense_distribution, monthly_overview, selected_currency
from app.services.budget_service import budget_alerts
from app.services.money import CURRENCIES


dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.get("/")
@login_required
def index():
    currency = selected_currency(current_user, request.args.get("currency"))
    summary = dashboard_summary(current_user, currency)
    return render_template("dashboard/index.html", summary=summary, currencies=CURRENCIES, alerts=budget_alerts(current_user, currency))


@dashboard_bp.get("/api/dashboard/monthly-overview")
@login_required
def monthly_overview_api():
    currency = selected_currency(current_user, request.args.get("currency"))
    return jsonify({"currency": currency, **monthly_overview(current_user, currency)})


@dashboard_bp.get("/api/dashboard/expense-distribution")
@login_required
def expense_distribution_api():
    currency = selected_currency(current_user, request.args.get("currency"))
    return jsonify({"currency": currency, "items": expense_distribution(current_user, currency)})
