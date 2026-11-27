from datetime import date

from app.extensions import db
from app.models import Category, Transaction, User


def _register_and_login(client):
    client.post(
        "/auth/register",
        data={"username": "financeuser", "email": "finance@example.com", "password": "safe-password", "confirm_password": "safe-password"},
    )
    client.post("/auth/login", data={"email": "finance@example.com", "password": "safe-password"})


def test_dashboard_and_chart_apis_keep_currencies_separate(client, app):
    _register_and_login(client)
    today = date.today()
    with app.app_context():
        user = User.query.filter_by(email="finance@example.com").one()
        income = Category(user=user, name="Salary", type="income", color="#16A34A", icon="wallet")
        expense = Category(user=user, name="Food", type="expense", color="#F97316", icon="utensils")
        db.session.add_all([income, expense])
        db.session.flush()
        db.session.add_all(
            [
                Transaction(user=user, category=income, title="USD salary", amount=10_000, currency="USD", type="income", transaction_date=today),
                Transaction(user=user, category=expense, title="USD lunch", amount=2_500, currency="USD", type="expense", transaction_date=today),
                Transaction(user=user, category=income, title="KRW salary", amount=100_000, currency="KRW", type="income", transaction_date=today),
            ]
        )
        db.session.commit()

    dashboard = client.get("/?currency=USD")
    overview = client.get("/api/dashboard/monthly-overview?currency=USD")
    distribution = client.get("/api/dashboard/expense-distribution?currency=USD")

    assert dashboard.status_code == 200
    assert b"$75.00" in dashboard.data
    assert b"records in KRW" in dashboard.data
    assert overview.json["currency"] == "USD"
    assert overview.json["income"][-1] == 10_000
    assert overview.json["expenses"][-1] == 2_500
    assert distribution.json["items"] == [{"name": "Food", "color": "#F97316", "amount": 2_500}]
