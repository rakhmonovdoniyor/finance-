from __future__ import annotations

from datetime import date, datetime, timezone
from app.extensions import db


class Transaction(db.Model):
    __tablename__ = "transactions"
    __table_args__ = (
        db.CheckConstraint("amount > 0", name="ck_transactions_positive_amount"),
        db.CheckConstraint("type IN ('income', 'expense')", name="ck_transactions_type"),
        db.Index("ix_transactions_user_date", "user_id", "transaction_date"),
        db.Index("ix_transactions_user_category", "user_id", "category_id"),
        db.Index("ix_transactions_user_type", "user_id", "type"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    # Amounts are stored as integer minor units; conversion lives in services.money.
    amount = db.Column(db.BigInteger, nullable=False)
    currency = db.Column(db.String(3), nullable=False, default="KRW")
    type = db.Column(db.String(10), nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    transaction_date = db.Column(db.Date, nullable=False, default=date.today, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    user = db.relationship("User", back_populates="transactions")
    category = db.relationship("Category", back_populates="transactions")

