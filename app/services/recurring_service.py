import calendar
from datetime import date, timedelta

from app.extensions import db
from app.models.recurring import RecurringTransaction
from app.models.transaction import Transaction
from app.models.user import User
from app.services.budget_service import evaluate_budgets_and_notify
from app.services.notification_service import create_notification_once
from app.utils.formatters import format_currency


def advance_date(current: date, frequency: str) -> date:
    """Compute the next run date for daily, weekly, monthly, or yearly schedules."""
    if frequency == "daily":
        return current + timedelta(days=1)
    if frequency == "weekly":
        return current + timedelta(weeks=1)
    if frequency == "monthly":
        month = current.month + 1
        year = current.year
        if month > 12:
            month = 1
            year += 1
        max_day = calendar.monthrange(year, month)[1]
        return date(year, month, min(current.day, max_day))
    if frequency == "yearly":
        year = current.year + 1
        max_day = calendar.monthrange(year, current.month)[1]
        return date(year, current.month, min(current.day, max_day))
    return current + timedelta(days=30)


def process_due_recurring(user: User, as_of: date | None = None) -> int:
    """Generate due recurring transactions idempotently without duplication."""
    today = as_of or date.today()
    rules = RecurringTransaction.query.filter(
        RecurringTransaction.user_id == user.id,
        RecurringTransaction.is_active.is_(True),
        RecurringTransaction.next_run_date <= today,
    ).all()

    generated_count = 0
    touched_months: set[tuple[int, int]] = set()

    for rule in rules:
        # Guard against generating more than 24 catch-up occurrences in one pass
        iterations = 0
        while rule.next_run_date <= today and iterations < 24:
            run_date = rule.next_run_date
            already_exists = Transaction.query.filter_by(
                user_id=user.id,
                recurring_id=rule.id,
                transaction_date=run_date,
            ).first()

            if not already_exists:
                tx = Transaction(
                    user_id=user.id,
                    category_id=rule.category_id,
                    recurring_id=rule.id,
                    title=rule.title,
                    amount=rule.amount,
                    type=rule.type,
                    transaction_date=run_date,
                    payment_method=rule.payment_method,
                    description=rule.description or f"Auto-generated ({rule.frequency})",
                )
                db.session.add(tx)
                generated_count += 1
                if rule.type == "expense":
                    touched_months.add((run_date.month, run_date.year))

                if user.notify_recurring:
                    amt_str = format_currency(rule.amount, user.currency)
                    create_notification_once(
                        user_id=user.id,
                        notif_type="recurring",
                        title=f"Recurring {rule.type.title()} Recorded",
                        message=f"{rule.title} ({amt_str}) was recorded for {run_date.isoformat()}.",
                        reference_key=f"recurring_{rule.id}_{run_date.isoformat()}",
                    )

            rule.last_generated_date = run_date
            rule.next_run_date = advance_date(run_date, rule.frequency)
            iterations += 1

    if generated_count > 0:
        db.session.commit()
        for month, year in touched_months:
            evaluate_budgets_and_notify(user, month, year)

    return generated_count
