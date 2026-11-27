from __future__ import annotations

import csv
from datetime import date
from io import StringIO

from sqlalchemy import func, or_

from app.extensions import db
from app.models import Category, Transaction, User
from app.services.money import from_minor_units


def filtered_transactions(user: User, filters: dict[str, object]) -> list[Transaction]:
    query = Transaction.query.filter_by(user_id=user.id)
    search = str(filters.get("q") or "").strip()
    if search:
        pattern = f"%{search}%"
        query = query.filter(or_(Transaction.title.ilike(pattern), Transaction.description.ilike(pattern)))
    if filters.get("type") in {"income", "expense"}:
        query = query.filter_by(type=filters["type"])
    if filters.get("currency"):
        query = query.filter_by(currency=filters["currency"])
    if filters.get("category_id"):
        query = query.filter_by(category_id=filters["category_id"])
    if filters.get("date_from"):
        query = query.filter(Transaction.transaction_date >= filters["date_from"])
    if filters.get("date_to"):
        query = query.filter(Transaction.transaction_date <= filters["date_to"])
    order = Transaction.transaction_date.asc() if filters.get("sort") == "oldest" else Transaction.transaction_date.desc()
    return query.order_by(order, Transaction.id.desc()).all()


def analytics_summary(user: User, currency: str, start: date, end: date) -> dict[str, object]:
    transactions = filtered_transactions(user, {"currency": currency, "date_from": start, "date_to": end})
    income = sum(item.amount for item in transactions if item.type == "income")
    expenses = sum(item.amount for item in transactions if item.type == "expense")
    category_rows = (
        db.session.query(Category.name, Category.color, func.coalesce(func.sum(Transaction.amount), 0))
        .join(Transaction, Transaction.category_id == Category.id)
        .filter(
            Transaction.user_id == user.id,
            Transaction.currency == currency,
            Transaction.type == "expense",
            Transaction.transaction_date >= start,
            Transaction.transaction_date <= end,
        )
        .group_by(Category.id, Category.name, Category.color)
        .order_by(func.sum(Transaction.amount).desc())
        .all()
    )
    return {
        "income": income,
        "expenses": expenses,
        "savings": income - expenses,
        "transactions": transactions,
        "categories": [{"name": name, "color": color, "amount": int(amount)} for name, color, amount in category_rows],
    }


def safe_csv_cell(value: object) -> str:
    text = str(value or "")
    return f"'{text}" if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


def transactions_csv(transactions: list[Transaction]) -> str:
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["Date", "Title", "Type", "Category", "Amount", "Currency", "Description"])
    for transaction in transactions:
        writer.writerow(
            [
                transaction.transaction_date.isoformat(),
                safe_csv_cell(transaction.title),
                transaction.type,
                safe_csv_cell(transaction.category.name),
                format(from_minor_units(transaction.amount, transaction.currency), "f"),
                transaction.currency,
                safe_csv_cell(transaction.description),
            ]
        )
    return output.getvalue()


def summary_csv(currency: str, start: date, end: date, summary: dict[str, object]) -> str:
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["Metric", "Amount", "Currency", "Start date", "End date"])
    for label, key in (("Income", "income"), ("Expenses", "expenses"), ("Savings", "savings")):
        writer.writerow([label, format(from_minor_units(int(summary[key]), currency), "f"), currency, start.isoformat(), end.isoformat()])
    return output.getvalue()
