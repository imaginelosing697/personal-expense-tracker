from sqlalchemy import extract, func

from app.extensions import db
from app.models.budget import Budget
from app.models.transaction import Transaction
from app.models.user import User
from app.services.notification_service import create_notification_once
from app.utils.formatters import format_currency


def _compute_status(spent: float, limit_amount: float) -> tuple[float, float, str]:
    """Return (remaining, utilization_percent, status) for a budget."""
    remaining = round(limit_amount - spent, 2)
    pct = round((spent / limit_amount) * 100, 1) if limit_amount > 0 else 0.0
    if pct > 100:
        status = "exceeded"
    elif pct >= 80:
        status = "warning"
    else:
        status = "ok"
    return remaining, pct, status


def get_budget_summary(user_id: int, month: int, year: int) -> dict:
    """Calculate overall and category-wise budget progress for a given month/year."""
    budgets = Budget.query.filter_by(user_id=user_id, month=month, year=year).all()

    total_spent = float(
        db.session.query(func.coalesce(func.sum(Transaction.amount), 0))
        .filter(
            Transaction.user_id == user_id,
            Transaction.type == "expense",
            extract("month", Transaction.transaction_date) == month,
            extract("year", Transaction.transaction_date) == year,
        )
        .scalar()
        or 0
    )

    cat_rows = (
        db.session.query(
            Transaction.category_id,
            func.coalesce(func.sum(Transaction.amount), 0),
        )
        .filter(
            Transaction.user_id == user_id,
            Transaction.type == "expense",
            extract("month", Transaction.transaction_date) == month,
            extract("year", Transaction.transaction_date) == year,
        )
        .group_by(Transaction.category_id)
        .all()
    )
    spent_by_cat = {cat_id: float(amt) for cat_id, amt in cat_rows}

    overall = None
    category_budgets = []

    for b in budgets:
        limit_amt = float(b.amount)
        if b.category_id is None:
            remaining, pct, status = _compute_status(total_spent, limit_amt)
            overall = {
                "id": b.id,
                "amount": limit_amt,
                "spent": round(total_spent, 2),
                "remaining": remaining,
                "utilization_pct": pct,
                "status": status,
            }
        else:
            cat_spent = spent_by_cat.get(b.category_id, 0.0)
            remaining, pct, status = _compute_status(cat_spent, limit_amt)
            category_budgets.append(
                {
                    "id": b.id,
                    "category_id": b.category_id,
                    "category_name": b.category.name if b.category else "Category",
                    "category_icon": b.category.icon if b.category else "fa-tag",
                    "category_color": b.category.color if b.category else "#4f46e5",
                    "amount": limit_amt,
                    "spent": round(cat_spent, 2),
                    "remaining": remaining,
                    "utilization_pct": pct,
                    "status": status,
                }
            )

    return {
        "month": month,
        "year": year,
        "total_spent": round(total_spent, 2),
        "overall": overall,
        "categories": sorted(
            category_budgets, key=lambda x: x["utilization_pct"], reverse=True
        ),
    }


def evaluate_budgets_and_notify(user: User, month: int, year: int) -> None:
    """Check monthly budgets and create deduplicated 80% warning or 100% exceeded alerts."""
    summary = get_budget_summary(user.id, month, year)
    items_to_check = []
    if summary["overall"]:
        items_to_check.append(("overall", "Monthly Budget", summary["overall"]))
    for c in summary["categories"]:
        items_to_check.append((f"cat_{c['category_id']}", c["category_name"], c))

    for key_prefix, label, info in items_to_check:
        pct = info["utilization_pct"]
        spent_str = format_currency(info["spent"], user.currency)
        limit_str = format_currency(info["amount"], user.currency)

        if pct > 100 and user.notify_budget_exceeded:
            create_notification_once(
                user_id=user.id,
                notif_type="budget_exceeded",
                title=f"{label} Exceeded",
                message=f"You have spent {spent_str} of your {limit_str} {label.lower()} ({pct}%).",
                reference_key=f"budget_exceeded_{key_prefix}_{year}_{month}",
            )
        elif pct >= 80 and user.notify_budget_warning:
            create_notification_once(
                user_id=user.id,
                notif_type="budget_warning",
                title=f"{label} Approaching Limit",
                message=f"You have used {pct}% ({spent_str} / {limit_str}) of your {label.lower()}.",
                reference_key=f"budget_warning_{key_prefix}_{year}_{month}",
            )
