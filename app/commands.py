from __future__ import annotations

import click
from flask import Flask

from app.services.category_service import seed_system_categories


def register_commands(app: Flask) -> None:
    @app.cli.command("seed-categories")
    def seed_categories_command() -> None:
        """Create built-in income and expense categories idempotently."""
        created = seed_system_categories()
        click.echo(f"System categories ready ({created} created).")
