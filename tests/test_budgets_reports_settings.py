from datetime import date

import pytest

from app.extensions import db
from app.models import Budget, Category, Transaction, User
from app.services.budget_service import BudgetValidationError, budget_usages, set_budget


def _register_and_login(client, username="phasefive", email="phasefive@example.com", password="safe-password"):
    client.post("/auth/register", data={"username": username, "email": email, "password": password, "confirm_password": password})
    client.post("/auth/login", data={"email": email, "password": password})


def _user_and_expense_category(app):
    with app.app_context():
        user = User.query.filter_by(email="phasefive@example.com").one()
        category = Category(user=user, name="Food", type="expense", color="#F97316", icon="utensils")
        db.session.add(category)
        db.session.commit()
        return user.id, category.id


def test_budget_usage_states_and_upsert(app, client):
    _register_and_login(client)
    user_id, category_id = _user_and_expense_category(app)
    today = date.today()
    with app.app_context():
        user = db.session.get(User, user_id)
        category = db.session.get(Category, category_id)
        db.session.add(Transaction(user=user, category=category, title="Groceries", amount=8_000, currency="USD", type="expense", transaction_date=today))
        db.session.commit()
        set_budget(user, {"amount": "100.00", "currency": "USD", "category_id": category_id, "month": today.month, "year": today.year})
        usage = budget_usages(user, "USD", today.year, today.month)[0]
        assert usage.spent == 8_000
        assert usage.state == "warning"

        set_budget(user, {"amount": "50.00", "currency": "USD", "category_id": category_id, "month": today.month, "year": today.year})
        usage = budget_usages(user, "USD", today.year, today.month)[0]
        assert Budget.query.count() == 1
        assert usage.state == "exceeded"

    assert client.get("/budgets/").status_code == 200


def test_budget_rejects_another_users_category(app, client):
    _register_and_login(client)
    user_id, _ = _user_and_expense_category(app)
    with app.app_context():
        user = db.session.get(User, user_id)
        other = User(username="budget-other", email="budget-other@example.com")
        other.set_password("safe-password")
        category = Category(user=other, name="Hidden", type="expense", color="#635BFF", icon="wallet")
        db.session.add_all([other, category])
        db.session.commit()
        with pytest.raises(BudgetValidationError):
            set_budget(user, {"amount": "100", "currency": "USD", "category_id": category.id, "month": 11, "year": 2026})


def test_csv_export_filters_user_data_and_prevents_formula_injection(client, app):
    _register_and_login(client)
    user_id, category_id = _user_and_expense_category(app)
    with app.app_context():
        user = db.session.get(User, user_id)
        category = db.session.get(Category, category_id)
        db.session.add(Transaction(user=user, category=category, title="=SUM(A1:A2)", amount=1_250, currency="USD", type="expense", description="@danger", transaction_date=date.today()))
        db.session.commit()

    export = client.get("/reports/transactions.csv?currency=USD")
    summary = client.get("/reports/summary.csv?currency=USD")

    assert export.status_code == 200
    assert "attachment; filename=transactions.csv" in export.headers["Content-Disposition"]
    assert b"'=SUM(A1:A2)" in export.data
    assert b"'@danger" in export.data
    assert summary.status_code == 200
    assert b"Expenses,12.50,USD" in summary.data


def test_settings_change_password_currency_and_delete_account(client, app):
    _register_and_login(client)
    currency = client.post("/settings/currency", data={"preferred_currency": "EUR"})
    password = client.post(
        "/settings/password",
        data={"current_password": "safe-password", "new_password": "new-safe-password", "confirm_password": "new-safe-password"},
    )
    client.post("/auth/logout")
    login = client.post("/auth/login", data={"email": "phasefive@example.com", "password": "new-safe-password"})
    deletion = client.post("/settings/delete", data={"current_password": "new-safe-password"})

    assert currency.status_code == 302
    assert password.status_code == 302
    assert login.status_code == 302
    assert deletion.status_code == 302
    with app.app_context():
        assert User.query.filter_by(email="phasefive@example.com").first() is None


def test_analytics_and_settings_pages_render(client):
    _register_and_login(client)

    analytics = client.get("/reports/analytics")
    settings = client.get("/settings/")

    assert analytics.status_code == 200
    assert b"Analytics" in analytics.data
    assert settings.status_code == 200
    assert b"Change password" in settings.data
