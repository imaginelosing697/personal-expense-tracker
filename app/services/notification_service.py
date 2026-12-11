from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.notification import Notification


def create_notification_once(
    user_id: int,
    notif_type: str,
    title: str,
    message: str,
    reference_key: str,
) -> Notification | None:
    """Create an in-app notification once per unique (user_id, reference_key)."""
    existing = Notification.query.filter_by(
        user_id=user_id, reference_key=reference_key
    ).first()
    if existing:
        return None

    notif = Notification(
        user_id=user_id,
        type=notif_type,
        title=title,
        message=message,
        reference_key=reference_key,
    )
    try:
        db.session.add(notif)
        db.session.commit()
        return notif
    except IntegrityError:
        db.session.rollback()
        return None


def get_unread_count(user_id: int) -> int:
    """Return count of unread notifications for a user."""
    return Notification.query.filter_by(user_id=user_id, is_read=False).count()


def get_recent_notifications(user_id: int, limit: int = 20) -> list[Notification]:
    """Return recent notifications for a user ordered newest first."""
    return (
        Notification.query.filter_by(user_id=user_id)
        .order_by(Notification.created_at.desc())
        .limit(limit)
        .all()
    )
