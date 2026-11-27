import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Budget, Category, Transaction, User


def test_application_starts(client):
    response = client.get("/")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/auth/login?next=%2F")


def test_core_models_persist(app):
    with app.app_context():
        user = User(username="tester", email="tester@example.com")
        user.set_password("safe-password")
        category = Category(name="Salary", type="income")
        db.session.add_all([user, category])
        db.session.flush()

        transaction = Transaction(
            user=user,
            category=category,
            title="November salary",
            amount=500000,
            currency="USD",
            type="income",
        )
        budget = Budget(user=user, amount=100000, currency="USD", month=11, year=2026)
        db.session.add_all([transaction, budget])
        db.session.commit()

        assert user.check_password("safe-password")
        assert Transaction.query.count() == 1
        assert Budget.query.count() == 1


def test_seed_categories_is_idempotent(app):
    runner = app.test_cli_runner()

    first_run = runner.invoke(args=["seed-categories"])
    second_run = runner.invoke(args=["seed-categories"])

    assert first_run.exit_code == 0
    assert "14 created" in first_run.output
    assert second_run.exit_code == 0
    assert "0 created" in second_run.output
    with app.app_context():
        assert Category.query.filter_by(user_id=None).count() == 14


def test_budget_partial_unique_indexes_reject_duplicate_periods(app):
    with app.app_context():
        user = User(username="budget-user", email="budget@example.com")
        user.set_password("safe-password")
        category = Category(name="Food", type="expense")
        db.session.add_all([user, category])
        db.session.flush()

        db.session.add(Budget(user=user, amount=50000, currency="USD", month=11, year=2026))
        db.session.commit()
        db.session.add(Budget(user=user, amount=60000, currency="USD", month=11, year=2026))
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()

        db.session.add(
            Budget(user=user, category=category, amount=20000, currency="USD", month=11, year=2026)
        )
        db.session.commit()
        db.session.add(
            Budget(user=user, category=category, amount=25000, currency="USD", month=11, year=2026)
        )
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()
