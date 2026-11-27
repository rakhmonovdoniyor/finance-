from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.extensions import db
from app.models import Budget, Category, Transaction, User
from app.services.category_service import available_categories
from app.services.money import CURRENCIES, MoneyValidationError, to_minor_units


class BudgetValidationError(ValueError):
    """Raised when a budget cannot be saved safely."""


@dataclass(frozen=True)
class BudgetUsage:
    budget: Budget
    spent: int
    remaining: int
    percentage: Decimal

    @property
    def state(self) -> str:
        if self.percentage > 100:
            return "exceeded"
        if self.percentage >= 80:
            return "warning"
        return "healthy"


def month_bounds(year: int, month: int) -> tuple[date, date]:
    start = date(year, month, 1)
    next_month = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return start, date.fromordinal(next_month.toordinal() - 1)


def _valid_expense_category(user_id: int, category_id: int | None) -> Category | None:
    if category_id is None:
        return None
    for category in available_categories(user_id, "expense"):
        if category.id == category_id:
            return category
    raise BudgetValidationError("Choose one of your expense categories.")


def set_budget(user: User, data: dict[str, object]) -> Budget:
    currency = str(data["currency"]).upper()
    month = int(data["month"])
    year = int(data["year"])
    category_id = int(data["category_id"]) if data.get("category_id") else None
    if currency not in CURRENCIES:
        raise BudgetValidationError("Choose a supported currency.")
    if not 1 <= month <= 12 or not 2000 <= year <= 9999:
        raise BudgetValidationError("Choose a valid month and year.")
    category = _valid_expense_category(user.id, category_id)
    try:
        amount = to_minor_units(str(data["amount"]), currency)
    except MoneyValidationError as exc:
        raise BudgetValidationError(str(exc)) from exc

    query = Budget.query.filter_by(user_id=user.id, currency=currency, month=month, year=year)
    budget = query.filter(Budget.category_id.is_(None)).first() if category is None else query.filter_by(category_id=category.id).first()
    if budget is None:
        budget = Budget(user=user, category=category, amount=amount, currency=currency, month=month, year=year)
        db.session.add(budget)
    else:
        budget.amount = amount
    db.session.commit()
    return budget


def delete_budget(budget: Budget) -> None:
    db.session.delete(budget)
    db.session.commit()


def expense_spent(user_id: int, currency: str, year: int, month: int, category_id: int | None = None) -> int:
    start, end = month_bounds(year, month)
    query = Transaction.query.filter_by(user_id=user_id, currency=currency, type="expense").filter(
        Transaction.transaction_date >= start, Transaction.transaction_date <= end
    )
    if category_id is not None:
        query = query.filter_by(category_id=category_id)
    return sum(transaction.amount for transaction in query.all())


def budget_usages(user: User, currency: str, year: int, month: int) -> list[BudgetUsage]:
    budgets = Budget.query.filter_by(user_id=user.id, currency=currency, year=year, month=month).order_by(Budget.category_id.is_not(None), Budget.id).all()
    usages = []
    for budget in budgets:
        spent = expense_spent(user.id, currency, year, month, budget.category_id)
        usages.append(BudgetUsage(budget=budget, spent=spent, remaining=budget.amount - spent, percentage=(Decimal(spent) * 100 / Decimal(budget.amount))))
    return usages


def budget_alerts(user: User, currency: str, today: date | None = None) -> list[BudgetUsage]:
    today = today or date.today()
    return [usage for usage in budget_usages(user, currency, today.year, today.month) if usage.percentage >= 80]
