from __future__ import annotations

from datetime import datetime, timezone

from app.extensions import db


class Budget(db.Model):
    __tablename__ = "budgets"
    __table_args__ = (
        db.CheckConstraint("amount > 0", name="ck_budgets_positive_amount"),
        db.CheckConstraint("month BETWEEN 1 AND 12", name="ck_budgets_valid_month"),
        db.Index("ix_budgets_user_period", "user_id", "year", "month"),
        db.Index(
            "uq_budgets_overall_period",
            "user_id",
            "currency",
            "month",
            "year",
            unique=True,
            sqlite_where=db.text("category_id IS NULL"),
            postgresql_where=db.text("category_id IS NULL"),
        ),
        db.Index(
            "uq_budgets_category_period",
            "user_id",
            "category_id",
            "currency",
            "month",
            "year",
            unique=True,
            sqlite_where=db.text("category_id IS NOT NULL"),
            postgresql_where=db.text("category_id IS NOT NULL"),
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id", ondelete="CASCADE"), nullable=True, index=True)
    # Amounts are stored as integer minor units; conversion lives in services.money.
    amount = db.Column(db.BigInteger, nullable=False)
    currency = db.Column(db.String(3), nullable=False, default="KRW")
    month = db.Column(db.SmallInteger, nullable=False)
    year = db.Column(db.SmallInteger, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))

    user = db.relationship("User", back_populates="budgets")
    category = db.relationship("Category", back_populates="budgets")
