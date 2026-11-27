from __future__ import annotations

from datetime import date

from app.extensions import db
from app.models import Category, Transaction, User
from app.services.money import CURRENCIES, MoneyValidationError, to_minor_units


class TransactionValidationError(ValueError):
    """Raised when a transaction violates a business rule."""


MAX_MINOR_UNITS = 9_999_999_999_999


def get_transaction_for_user(transaction_id: int, user_id: int) -> Transaction | None:
    return Transaction.query.filter_by(id=transaction_id, user_id=user_id).first()


def _validated_transaction_values(user: User, data: dict[str, object]) -> dict[str, object]:
    transaction_type = str(data["type"])
    currency = str(data["currency"]).upper()
    title = str(data["title"]).strip()
    description = str(data.get("description") or "").strip() or None
    category_id = int(data["category_id"])
    transaction_date = data["transaction_date"]

    if transaction_type not in {"income", "expense"}:
        raise TransactionValidationError("Choose a valid transaction type.")
    if currency not in CURRENCIES:
        raise TransactionValidationError("Choose a supported currency.")
    if not title or len(title) > 160:
        raise TransactionValidationError("Title must contain 1 to 160 characters.")
    if not isinstance(transaction_date, date):
        raise TransactionValidationError("Enter a valid transaction date.")

    category = Category.query.filter(
        Category.id == category_id,
        (Category.user_id.is_(None)) | (Category.user_id == user.id),
    ).first()
    if category is None:
        raise TransactionValidationError("Choose one of your available categories.")
    if category.type != transaction_type:
        raise TransactionValidationError("The selected category does not match the transaction type.")

    try:
        amount = to_minor_units(str(data["amount"]), currency)
    except MoneyValidationError as exc:
        raise TransactionValidationError(str(exc)) from exc
    if amount > MAX_MINOR_UNITS:
        raise TransactionValidationError("Amount is too large.")

    return {
        "title": title,
        "amount": amount,
        "currency": currency,
        "type": transaction_type,
        "category_id": category.id,
        "description": description,
        "transaction_date": transaction_date,
    }


def create_transaction(user: User, data: dict[str, object]) -> Transaction:
    transaction = Transaction(user=user, **_validated_transaction_values(user, data))
    db.session.add(transaction)
    db.session.commit()
    return transaction


def update_transaction(transaction: Transaction, user: User, data: dict[str, object]) -> Transaction:
    for attribute, value in _validated_transaction_values(user, data).items():
        setattr(transaction, attribute, value)
    db.session.commit()
    return transaction


def delete_transaction(transaction: Transaction) -> None:
    db.session.delete(transaction)
    db.session.commit()
