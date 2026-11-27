from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from sqlalchemy import func

from app.extensions import db
from app.models import Category, Transaction, User
from app.services.money import CURRENCIES


@dataclass(frozen=True)
class DashboardSummary:
    currency: str
    total_balance: int
    total_income: int
    total_expenses: int
    monthly_savings: int
    recent_transactions: list[Transaction]
    other_currencies: list[str]


def selected_currency(user: User, requested_currency: str | None) -> str:
    """Use the requested supported currency, otherwise the user's preference."""
    return requested_currency if requested_currency in CURRENCIES else user.preferred_currency


def _sum_amount(user_id: int, currency: str, transaction_type: str, start: date | None = None, end: date | None = None) -> int:
    query = db.session.query(func.coalesce(func.sum(Transaction.amount), 0)).filter_by(
        user_id=user_id, currency=currency, type=transaction_type
    )
    if start:
        query = query.filter(Transaction.transaction_date >= start)
    if end:
        query = query.filter(Transaction.transaction_date <= end)
    return int(query.scalar() or 0)


def _month_bounds(reference_date: date) -> tuple[date, date]:
    start = reference_date.replace(day=1)
    if start.month == 12:
        next_month = start.replace(year=start.year + 1, month=1)
    else:
        next_month = start.replace(month=start.month + 1)
    return start, date.fromordinal(next_month.toordinal() - 1)


def dashboard_summary(user: User, currency: str, today: date | None = None) -> DashboardSummary:
    today = today or date.today()
    month_start, month_end = _month_bounds(today)
    income = _sum_amount(user.id, currency, "income")
    expenses = _sum_amount(user.id, currency, "expense")
    monthly_income = _sum_amount(user.id, currency, "income", month_start, month_end)
    monthly_expenses = _sum_amount(user.id, currency, "expense", month_start, month_end)
    recent_transactions = (
        Transaction.query.filter_by(user_id=user.id, currency=currency)
        .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
        .limit(8)
        .all()
    )
    other_currencies = [
        row[0]
        for row in db.session.query(Transaction.currency)
        .filter(Transaction.user_id == user.id, Transaction.currency != currency)
        .distinct()
        .order_by(Transaction.currency)
        .all()
    ]
    return DashboardSummary(
        currency=currency,
        total_balance=income - expenses,
        total_income=income,
        total_expenses=expenses,
        monthly_savings=monthly_income - monthly_expenses,
        recent_transactions=recent_transactions,
        other_currencies=other_currencies,
    )


def _month_starts(today: date, count: int = 6) -> list[date]:
    months: list[date] = []
    year, month = today.year, today.month
    for _ in range(count):
        months.append(date(year, month, 1))
        if month == 1:
            year, month = year - 1, 12
        else:
            month -= 1
    return list(reversed(months))


def monthly_overview(user: User, currency: str, today: date | None = None) -> dict[str, list[int] | list[str]]:
    today = today or date.today()
    months = _month_starts(today)
    income: list[int] = []
    expenses: list[int] = []
    for month_start in months:
        start, end = _month_bounds(month_start)
        income.append(_sum_amount(user.id, currency, "income", start, end))
        expenses.append(_sum_amount(user.id, currency, "expense", start, end))
    return {"labels": [month.strftime("%b %Y") for month in months], "income": income, "expenses": expenses}


def expense_distribution(user: User, currency: str, today: date | None = None) -> list[dict[str, str | int]]:
    today = today or date.today()
    month_start, month_end = _month_bounds(today)
    rows = (
        db.session.query(Category.name, Category.color, func.coalesce(func.sum(Transaction.amount), 0))
        .join(Transaction, Transaction.category_id == Category.id)
        .filter(
            Transaction.user_id == user.id,
            Transaction.currency == currency,
            Transaction.type == "expense",
            Transaction.transaction_date >= month_start,
            Transaction.transaction_date <= month_end,
        )
        .group_by(Category.id, Category.name, Category.color)
        .order_by(func.sum(Transaction.amount).desc())
        .all()
    )
    return [{"name": name, "color": color, "amount": int(amount)} for name, color, amount in rows]
