from datetime import datetime, timezone

from app.extensions import db


class SavingsGoal(db.Model):
    """Personal savings goal with target amount, current saved amount, and deadline."""

    __tablename__ = "savings_goals"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = db.Column(db.String(150), nullable=False)
    target_amount = db.Column(db.Numeric(12, 2), nullable=False)
    current_amount = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    target_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="in_progress")
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    @property
    def progress_percent(self) -> float:
        """Calculate completion percentage capped at 100%."""
        target = float(self.target_amount or 0)
        if target <= 0:
            return 0.0
        return min(round((float(self.current_amount or 0) / target) * 100, 1), 100.0)

    @property
    def remaining_amount(self) -> float:
        """Calculate remaining amount needed to reach target."""
        return max(float(self.target_amount or 0) - float(self.current_amount or 0), 0.0)

    def __repr__(self) -> str:
        return f"<SavingsGoal {self.name} ({self.progress_percent}%)>"
