from datetime import datetime, timezone

from app.extensions import db


class Category(db.Model):
    """Income or expense category (predefined or user-created custom)."""

    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    name = db.Column(db.String(80), nullable=False)
    type = db.Column(db.String(10), nullable=False)  # 'income' or 'expense'
    icon = db.Column(db.String(60), nullable=False, default="fa-tag")
    color = db.Column(db.String(20), nullable=False, default="#4f46e5")
    is_custom = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    transactions = db.relationship("Transaction", backref="category", lazy="dynamic")
    budgets = db.relationship(
        "Budget", backref="category", lazy="dynamic", cascade="all, delete-orphan"
    )
    recurring_transactions = db.relationship(
        "RecurringTransaction", backref="category", lazy="dynamic"
    )

    def to_dict(self) -> dict:
        """Serialize category for JSON API responses."""
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "icon": self.icon,
            "color": self.color,
            "is_custom": self.is_custom,
        }

    def __repr__(self) -> str:
        return f"<Category {self.name} ({self.type})>"
