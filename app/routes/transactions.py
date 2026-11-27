from __future__ import annotations

from datetime import date

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_
from wtforms.fields import SelectChoice

from app.forms import TransactionForm
from app.models import Transaction
from app.services.category_service import available_categories
from app.services.money import CURRENCIES, from_minor_units
from app.services.transaction_service import (
    TransactionValidationError,
    create_transaction,
    delete_transaction,
    get_transaction_for_user,
    update_transaction,
)


transactions_bp = Blueprint("transactions", __name__, url_prefix="/transactions")
PER_PAGE = 20


def _set_category_choices(form: TransactionForm) -> None:
    categories = available_categories(current_user.id)
    form.category_id.choices = [SelectChoice(value=category.id, label=category.name) for category in categories]


def _form_error_for_validation(form: TransactionForm, error: TransactionValidationError) -> None:
    message = str(error)
    if "Amount" in message or "amount" in message or "decimal" in message or "whole" in message:
        form.amount.errors.append(message)
    elif "category" in message.lower():
        form.category_id.errors.append(message)
    else:
        form.type.errors.append(message)


@transactions_bp.get("/")
@login_required
def index():
    query = Transaction.query.filter_by(user_id=current_user.id)
    search = request.args.get("q", "").strip()
    transaction_type = request.args.get("type", "")
    currency = request.args.get("currency", "")
    category_id = request.args.get("category", type=int)
    sort = request.args.get("sort", "newest")

    if search:
        pattern = f"%{search}%"
        query = query.filter(or_(Transaction.title.ilike(pattern), Transaction.description.ilike(pattern)))
    if transaction_type in {"income", "expense"}:
        query = query.filter_by(type=transaction_type)
    if currency in CURRENCIES:
        query = query.filter_by(currency=currency)
    if category_id:
        query = query.filter_by(category_id=category_id)
    for parameter, comparison in (
        ("date_from", lambda value: Transaction.transaction_date >= value),
        ("date_to", lambda value: Transaction.transaction_date <= value),
    ):
        raw_value = request.args.get(parameter, "")
        if raw_value:
            try:
                query = query.filter(comparison(date.fromisoformat(raw_value)))
            except ValueError:
                flash(f"Ignored invalid {parameter.replace('_', ' ')}.", "warning")

    order_column = Transaction.transaction_date.asc() if sort == "oldest" else Transaction.transaction_date.desc()
    pagination = query.order_by(order_column, Transaction.id.desc()).paginate(page=request.args.get("page", 1, type=int), per_page=PER_PAGE, error_out=False)
    return render_template(
        "transactions/index.html",
        transactions=pagination,
        categories=available_categories(current_user.id),
        currencies=CURRENCIES,
        selected={"q": search, "type": transaction_type, "currency": currency, "category": category_id, "sort": sort},
    )


@transactions_bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    form = TransactionForm(currency=current_user.preferred_currency)
    _set_category_choices(form)
    if form.validate_on_submit():
        try:
            create_transaction(current_user, form.data)
        except TransactionValidationError as exc:
            _form_error_for_validation(form, exc)
        else:
            flash("Transaction added.", "success")
            return redirect(url_for("transactions.index"))
    return render_template("transactions/form.html", form=form, page_title="Add transaction")


@transactions_bp.get("/<int:transaction_id>")
@login_required
def detail(transaction_id: int):
    transaction = get_transaction_for_user(transaction_id, current_user.id)
    if transaction is None:
        abort(404)
    return render_template("transactions/detail.html", transaction=transaction)


@transactions_bp.route("/<int:transaction_id>/edit", methods=["GET", "POST"])
@login_required
def edit(transaction_id: int):
    transaction = get_transaction_for_user(transaction_id, current_user.id)
    if transaction is None:
        abort(404)
    form = TransactionForm(obj=transaction)
    _set_category_choices(form)
    if request.method == "GET":
        form.amount.data = format(from_minor_units(transaction.amount, transaction.currency), "f")
    if form.validate_on_submit():
        try:
            update_transaction(transaction, current_user, form.data)
        except TransactionValidationError as exc:
            _form_error_for_validation(form, exc)
        else:
            flash("Transaction updated.", "success")
            return redirect(url_for("transactions.detail", transaction_id=transaction.id))
    return render_template("transactions/form.html", form=form, page_title="Edit transaction")


@transactions_bp.post("/<int:transaction_id>/delete")
@login_required
def delete(transaction_id: int):
    transaction = get_transaction_for_user(transaction_id, current_user.id)
    if transaction is None:
        abort(404)
    delete_transaction(transaction)
    flash("Transaction deleted.", "success")
    return redirect(url_for("transactions.index"))
