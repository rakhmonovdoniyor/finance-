from __future__ import annotations

from datetime import date

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from wtforms.fields import SelectChoice

from app.forms import BudgetForm
from app.models import Budget
from app.services.budget_service import BudgetValidationError, budget_usages, delete_budget, set_budget
from app.services.category_service import available_categories
from app.services.money import CURRENCIES


budgets_bp = Blueprint("budgets", __name__, url_prefix="/budgets")


def _period() -> tuple[int, int]:
    today = date.today()
    month = request.args.get("month", today.month, type=int)
    year = request.args.get("year", today.year, type=int)
    return (month if month and 1 <= month <= 12 else today.month, year if year and 2000 <= year <= 9999 else today.year)


def _set_category_choices(form: BudgetForm) -> None:
    form.category_id.choices = [SelectChoice(value=0, label="Overall monthly budget")] + [
        SelectChoice(value=category.id, label=category.name) for category in available_categories(current_user.id, "expense")
    ]


@budgets_bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    month, year = _period()
    currency = request.args.get("currency") if request.args.get("currency") in CURRENCIES else current_user.preferred_currency
    form = BudgetForm(currency=currency, month=month, year=year)
    _set_category_choices(form)
    if form.validate_on_submit():
        try:
            set_budget(current_user, form.data)
        except BudgetValidationError as exc:
            form.amount.errors.append(str(exc))
        else:
            flash("Budget saved.", "success")
            return redirect(url_for("budgets.index", currency=form.currency.data, month=form.month.data, year=form.year.data))
    usages = budget_usages(current_user, currency, year, month)
    return render_template("budgets/index.html", form=form, usages=usages, currency=currency, month=month, year=year, currencies=CURRENCIES)


@budgets_bp.post("/<int:budget_id>/delete")
@login_required
def delete(budget_id: int):
    budget = Budget.query.filter_by(id=budget_id, user_id=current_user.id).first()
    if budget is None:
        abort(404)
    currency, month, year = budget.currency, budget.month, budget.year
    delete_budget(budget)
    flash("Budget deleted.", "success")
    return redirect(url_for("budgets.index", currency=currency, month=month, year=year))
