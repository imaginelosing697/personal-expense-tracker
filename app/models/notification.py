from datetime import datetime, timezone

from app.extensions import db


class Notification(db.Model):
    """In-app notification with deduplication key to prevent alert spam."""

    __tablename__ = "notifications"
    __table_args__ = (
        db.UniqueConstraint(
            "user_id", "reference_key", name="uq_notifications_user_ref"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    type = db.Column(db.String(40), nullable=False)  # budget_warning, budget_exceeded, goal_completed, recurring
    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.String(500), nullable=False)
    reference_key = db.Column(db.String(120), nullable=True)
    is_read = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    def __repr__(self) -> str:
        return f"<Notification {self.type}: {self.title}>"
