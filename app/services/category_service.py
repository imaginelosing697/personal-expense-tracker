from sqlalchemy import or_

from app.extensions import db
from app.models.category import Category
from app.utils.constants import EXPENSE_CATEGORIES, INCOME_CATEGORIES


def ensure_predefined_categories() -> None:
    """Seed global predefined expense and income categories if not already present."""
    existing = Category.query.filter(Category.user_id.is_(None)).count()
    if existing > 0:
        return

    for item in EXPENSE_CATEGORIES:
        db.session.add(
            Category(
                user_id=None,
                name=item["name"],
                type="expense",
                icon=item["icon"],
                color=item["color"],
                is_custom=False,
            )
        )
    for item in INCOME_CATEGORIES:
        db.session.add(
            Category(
                user_id=None,
                name=item["name"],
                type="income",
                icon=item["icon"],
                color=item["color"],
                is_custom=False,
            )
        )
    db.session.commit()


def get_user_categories(user_id: int, cat_type: str | None = None) -> list[Category]:
    """Return predefined and user-specific custom categories, optionally filtered by type."""
    query = Category.query.filter(
        or_(Category.user_id.is_(None), Category.user_id == user_id)
    )
    if cat_type in ("income", "expense"):
        query = query.filter(Category.type == cat_type)
    return query.order_by(Category.is_custom.asc(), Category.name.asc()).all()


def get_accessible_category(user_id: int, category_id: int) -> Category | None:
    """Return a category only if it is predefined or owned by the given user."""
    return Category.query.filter(
        Category.id == category_id,
        or_(Category.user_id.is_(None), Category.user_id == user_id),
    ).first()
