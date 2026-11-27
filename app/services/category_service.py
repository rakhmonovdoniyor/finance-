from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import or_

from app.extensions import db
from app.models import Category


SYSTEM_CATEGORIES: tuple[tuple[str, str, str, str], ...] = (
    ("Salary", "income", "#16A34A", "wallet"),
    ("Freelance", "income", "#0EA5E9", "briefcase"),
    ("Business", "income", "#6366F1", "building-2"),
    ("Investment", "income", "#8B5CF6", "chart-no-axes-combined"),
    ("Other Income", "income", "#14B8A6", "circle-plus"),
    ("Food", "expense", "#F97316", "utensils"),
    ("Transportation", "expense", "#3B82F6", "car"),
    ("Shopping", "expense", "#EC4899", "shopping-bag"),
    ("Education", "expense", "#8B5CF6", "graduation-cap"),
    ("Healthcare", "expense", "#EF4444", "heart-pulse"),
    ("Housing", "expense", "#64748B", "house"),
    ("Entertainment", "expense", "#F59E0B", "music"),
    ("Bills", "expense", "#06B6D4", "receipt"),
    ("Other Expenses", "expense", "#94A3B8", "circle-minus"),
)

CATEGORY_COLORS = ("#635BFF", "#0EA5E9", "#16A34A", "#F59E0B", "#EF4444", "#EC4899", "#8B5CF6", "#64748B")
CATEGORY_ICONS = (
    "briefcase", "building-2", "car", "circle-minus", "circle-plus", "graduation-cap", "heart-pulse",
    "house", "music", "receipt", "shopping-bag", "utensils", "wallet",
)


def seed_system_categories() -> int:
    """Create missing global categories without changing existing records."""
    created = 0
    existing: Sequence[Category] = Category.query.filter_by(user_id=None).all()
    existing_keys = {(category.name, category.type) for category in existing}

    for name, category_type, color, icon in SYSTEM_CATEGORIES:
        if (name, category_type) not in existing_keys:
            db.session.add(Category(name=name, type=category_type, color=color, icon=icon))
            created += 1

    if created:
        db.session.commit()
    return created


def available_categories(user_id: int, category_type: str | None = None) -> list[Category]:
    """Return global categories plus categories owned by a specific user."""
    query = Category.query.filter(or_(Category.user_id.is_(None), Category.user_id == user_id))
    if category_type:
        query = query.filter_by(type=category_type)
    return query.order_by(Category.user_id.is_not(None), Category.name).all()


def custom_category_or_none(category_id: int, user_id: int) -> Category | None:
    return Category.query.filter_by(id=category_id, user_id=user_id).first()


def category_is_in_use(category: Category) -> bool:
    return bool(category.transactions or category.budgets)
