from datetime import datetime, timezone

from app.extensions import db


class RecurringTransaction(db.Model):
    """Scheduled recurring income or expense rule for idempotent generation."""

    __tablename__ = "recurring_transactions"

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
    title = db.Column(db.String(150), nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    type = db.Column(db.String(10), nullable=False)
    payment_method = db.Column(db.String(50), nullable=False, default="Bank Transfer")
    frequency = db.Column(db.String(20), nullable=False)  # daily, weekly, monthly, yearly
    start_date = db.Column(db.Date, nullable=False)
    next_run_date = db.Column(db.Date, nullable=False, index=True)
    last_generated_date = db.Column(db.Date, nullable=True)
    description = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    generated_transactions = db.relationship(
        "Transaction", backref="recurring_rule", lazy="dynamic"
    )

    def __repr__(self) -> str:
        return f"<RecurringTransaction {self.title} ({self.frequency})>"
