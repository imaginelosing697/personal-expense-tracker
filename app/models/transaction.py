from datetime import datetime, timezone

from app.extensions import db


class Transaction(db.Model):
    """Individual income or expense transaction belonging to a user."""

    __tablename__ = "transactions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    category_id = db.Column(
        db.Integer,
        db.ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
    )
    recurring_id = db.Column(
        db.Integer,
        db.ForeignKey("recurring_transactions.id", ondelete="SET NULL"),
        nullable=True,
    )
    title = db.Column(db.String(150), nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    type = db.Column(db.String(10), nullable=False)  # 'income' or 'expense'
    transaction_date = db.Column(db.Date, nullable=False, index=True)
    payment_method = db.Column(db.String(50), nullable=False, default="Cash")
    description = db.Column(db.String(500), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    def to_dict(self) -> dict:
        """Serialize transaction for JSON API responses."""
        return {
            "id": self.id,
            "category_id": self.category_id,
            "category_name": self.category.name if self.category else "",
            "category_icon": self.category.icon if self.category else "fa-tag",
            "category_color": self.category.color if self.category else "#4f46e5",
            "title": self.title,
            "amount": float(self.amount),
            "type": self.type,
            "transaction_date": self.transaction_date.isoformat(),
            "payment_method": self.payment_method,
            "description": self.description or "",
            "notes": self.notes or "",
            "recurring_id": self.recurring_id,
        }

    def __repr__(self) -> str:
        return f"<Transaction {self.title} {self.type} {self.amount}>"
