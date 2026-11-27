from app.extensions import db
from app.models import User


def register(client, *, username="newuser", email="NewUser@Example.com", password="safe-password"):
    return client.post(
        "/auth/register",
        data={
            "username": username,
            "email": email,
            "password": password,
            "confirm_password": password,
        },
        follow_redirects=False,
    )


def test_registration_hashes_password_and_normalizes_email(client, app):
    response = register(client)

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/auth/login")
    with app.app_context():
        user = User.query.filter_by(email="newuser@example.com").one()
        assert user.username == "newuser"
        assert user.password_hash != "safe-password"
        assert user.check_password("safe-password")


def test_registration_rejects_duplicate_email_and_mismatched_password(client, app):
    assert register(client).status_code == 302

    duplicate = register(client, username="anotheruser", email="newuser@example.com")
    mismatch = client.post(
        "/auth/register",
        data={
            "username": "thirduser",
            "email": "third@example.com",
            "password": "safe-password",
            "confirm_password": "different-password",
        },
    )

    assert b"An account already uses this email address." in duplicate.data
    assert b"Passwords must match." in mismatch.data
    with app.app_context():
        assert User.query.count() == 1


def test_login_logout_and_protected_dashboard(client, app):
    register(client)

    failed_login = client.post(
        "/auth/login", data={"email": "newuser@example.com", "password": "incorrect-password"}
    )
    successful_login = client.post(
        "/auth/login?next=/", data={"email": "newuser@example.com", "password": "safe-password"}
    )
    dashboard = client.get("/")
    logout = client.post("/auth/logout", follow_redirects=False)

    assert b"Invalid email or password." in failed_login.data
    assert successful_login.status_code == 302
    assert successful_login.headers["Location"].endswith("/")
    assert dashboard.status_code == 200
    assert b"Your money at a glance" in dashboard.data
    assert logout.status_code == 302
    assert client.get("/").status_code == 302


def test_login_rejects_external_next_url(client):
    register(client)

    response = client.post(
        "/auth/login?next=https://malicious.example",
        data={"email": "newuser@example.com", "password": "safe-password"},
        follow_redirects=False,
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")
