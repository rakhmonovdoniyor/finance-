from __future__ import annotations

from datetime import datetime, timezone

from app.extensions import db


class Category(db.Model):
    __tablename__ = "categories"
    __table_args__ = (
        db.CheckConstraint("type IN ('income', 'expense')", name="ck_categories_type"),
        db.UniqueConstraint("user_id", "name", "type", name="uq_categories_user_name_type"),
        db.Index("ix_categories_user_type", "user_id", "type"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    name = db.Column(db.String(80), nullable=False)
    type = db.Column(db.String(10), nullable=False, index=True)
    color = db.Column(db.String(7), nullable=False, default="#635BFF")
    icon = db.Column(db.String(50), nullable=False, default="circle")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))

    user = db.relationship("User", back_populates="categories")
    transactions = db.relationship("Transaction", back_populates="category")
    budgets = db.relationship("Budget", back_populates="category")

    @property
    def is_system_category(self) -> bool:
        return self.user_id is None
