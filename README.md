# Finly — Personal Finance Tracker

Finly is a full-stack Flask application for recording personal income and expenses, setting budgets, visualizing financial activity, and exporting data safely. It is designed as a portfolio project with a modular, explainable architecture.

## Features

- Secure registration, login, logout, CSRF protection, password hashing, and auth rate limits
- System and custom categories with ownership checks
- Transaction CRUD, search, filters, date ranges, sorting, pagination, and user data isolation
- Integer minor-unit money handling for KRW, USD, UZS, and EUR
- Per-currency dashboard totals and Chart.js visualizations
- Monthly overall and category budgets with 80% and exceeded alerts
- Custom-range analytics and CSV export with spreadsheet-formula injection protection
- Preferred-currency and password settings, plus permanent account deletion
- Responsive navigation, light/dark mode, toast feedback, and friendly error pages

## Screenshots

Add screenshots of the Dashboard, Transactions, Budgets, and Analytics pages here before publishing the repository.

## Stack

- Python 3.12+, Flask, Jinja2
- Flask-SQLAlchemy, Flask-Migrate, Flask-Login, Flask-WTF, Flask-Limiter
- SQLite for development; PostgreSQL-ready SQLAlchemy models
- Chart.js, custom CSS, vanilla JavaScript
- pytest and pytest-cov

## Installation

    git clone <your-repository-url>
    cd personal-finance-tracker
    py -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    Copy-Item .env.example .env

Set a long random value for SECRET_KEY in .env. For production, set FLASK_CONFIG=production and SESSION_COOKIE_SECURE=true.

## Database setup

    .\.venv\Scripts\flask.exe --app run.py db upgrade
    .\.venv\Scripts\flask.exe --app run.py seed-categories

The seed command is idempotent: it creates missing system categories without duplicating existing ones.

## Run locally

    .\.venv\Scripts\python.exe run.py

Open http://127.0.0.1:5000/auth/register.

## Tests

    .\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing

## Design decisions

### Integer minor units

Financial values are stored as integers, never floats. For example, USD 12.50 is stored as 1250; KRW 1,000 is stored as 1000. This prevents binary floating-point rounding errors and avoids SQLite's weak fixed-precision numeric behavior.

### No cross-currency totals

Each transaction and budget stores its currency. Dashboard, budget, analytics, and report totals use only the selected currency. Exchange-rate conversion is deliberately not implemented, so incompatible values are never combined.

### Service-layer business logic

Routes parse a request and render a response. Money conversion, transaction validation, budget usage, analytics, and CSV generation live in app/services/, where they are testable without templates.

### Security

The project uses ORM queries, CSRF tokens, secure session settings, safe post-login redirects, rate limits, ownership checks, security headers, and CSV-cell sanitization.

## Future improvements

- Exchange-rate provider and opt-in currency conversion
- Password-reset and email-verification flows
- OAuth sign-in
- Real notifications
- Localized UI
- PostgreSQL deployment configuration and CI/CD
