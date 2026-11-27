from app.extensions import db
from app.models import Category, Transaction, User


def _register_and_login(client, username="owner", email="owner@example.com"):
    client.post(
        "/auth/register",
        data={"username": username, "email": email, "password": "safe-password", "confirm_password": "safe-password"},
    )
    response = client.post("/auth/login", data={"email": email, "password": "safe-password"})
    assert response.status_code == 302


def _custom_category(app, email="owner@example.com", name="Food", category_type="expense"):
    with app.app_context():
        user = User.query.filter_by(email=email).one()
        category = Category(user=user, name=name, type=category_type, color="#F97316", icon="utensils")
        db.session.add(category)
        db.session.commit()
        return category.id


def _transaction_data(category_id, **overrides):
    data = {
        "title": "Market groceries",
        "amount": "12.50",
        "type": "expense",
        "category_id": str(category_id),
        "currency": "USD",
        "description": "Weekly shop",
        "transaction_date": "2026-11-06",
    }
    data.update(overrides)
    return data


def test_transaction_crud_search_and_minor_unit_storage(client, app):
    _register_and_login(client)
    category_id = _custom_category(app)

    created = client.post("/transactions/new", data=_transaction_data(category_id))
    assert created.status_code == 302
    with app.app_context():
        transaction = Transaction.query.one()
        transaction_id = transaction.id
        assert transaction.amount == 1250

    listing = client.get("/transactions/?q=groceries&type=expense&currency=USD")
    detail = client.get(f"/transactions/{transaction_id}")
    edited = client.post(
        f"/transactions/{transaction_id}/edit",
        data=_transaction_data(category_id, title="Supermarket", amount="20.00"),
    )
    deleted = client.post(f"/transactions/{transaction_id}/delete")

    assert b"Market groceries" in listing.data
    assert detail.status_code == 200
    assert edited.status_code == 302
    assert deleted.status_code == 302
    with app.app_context():
        assert Transaction.query.count() == 0


def test_transaction_rejects_mismatched_or_foreign_category(client, app):
    _register_and_login(client)
    income_category_id = _custom_category(app, name="Salary", category_type="income")

    mismatch = client.post("/transactions/new", data=_transaction_data(income_category_id))
    assert b"does not match the transaction type" in mismatch.data

    with app.app_context():
        other = User(username="other", email="other@example.com")
        other.set_password("safe-password")
        foreign_category = Category(user=other, name="Private", type="expense", color="#635BFF", icon="wallet")
        db.session.add_all([other, foreign_category])
        db.session.commit()
        foreign_category_id = foreign_category.id

    foreign = client.post("/transactions/new", data=_transaction_data(foreign_category_id))
    assert foreign.status_code == 200
    with app.app_context():
        assert Transaction.query.count() == 0


def test_user_cannot_access_another_users_transaction(client, app):
    _register_and_login(client)
    with app.app_context():
        other = User(username="other", email="other@example.com")
        other.set_password("safe-password")
        category = Category(user=other, name="Private", type="expense", color="#635BFF", icon="wallet")
        db.session.add_all([other, category])
        db.session.flush()
        transaction = Transaction(
            user=other,
            category=category,
            title="Private record",
            amount=1000,
            currency="KRW",
            type="expense",
        )
        db.session.add(transaction)
        db.session.commit()
        transaction_id = transaction.id

    assert client.get(f"/transactions/{transaction_id}").status_code == 404
    assert client.post(f"/transactions/{transaction_id}/delete").status_code == 404


def test_category_crud_and_delete_when_in_use(client, app):
    _register_and_login(client)
    created = client.post(
        "/categories/new",
        data={"name": "Travel", "type": "expense", "color": "#0EA5E9", "icon": "car"},
    )
    assert created.status_code == 302

    with app.app_context():
        category = Category.query.filter_by(name="Travel").one()
        category_id = category.id
    updated = client.post(
        f"/categories/{category_id}/edit",
        data={"name": "Trips", "type": "expense", "color": "#0EA5E9", "icon": "car"},
    )
    assert updated.status_code == 302
    client.post("/transactions/new", data=_transaction_data(category_id, title="Train ticket"))
    cannot_delete = client.post(f"/categories/{category_id}/delete")

    assert cannot_delete.status_code == 302
    with app.app_context():
        assert db.session.get(Category, category_id) is not None
    invalid_type_change = client.post(
        f"/categories/{category_id}/edit",
        data={"name": "Trips", "type": "income", "color": "#0EA5E9", "icon": "car"},
    )
    assert b"cannot change between income and expense" in invalid_type_change.data


def test_transaction_pagination_keeps_filters(client, app):
    _register_and_login(client)
    category_id = _custom_category(app)
    with app.app_context():
        user = User.query.filter_by(email="owner@example.com").one()
        category = db.session.get(Category, category_id)
        db.session.add_all(
            [
                Transaction(
                    user=user,
                    category=category,
                    title=f"Expense {index}",
                    amount=100,
                    currency="USD",
                    type="expense",
                )
                for index in range(21)
            ]
        )
        db.session.commit()

    response = client.get("/transactions/?page=2&type=expense")

    assert response.status_code == 200
    assert b"Page 2 of 2" in response.data
