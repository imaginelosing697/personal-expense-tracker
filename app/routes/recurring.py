from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models.recurring import RecurringTransaction
from app.services.category_service import get_accessible_category, get_user_categories
from app.services.recurring_service import process_due_recurring
from app.utils.constants import PAYMENT_METHODS, RECURRING_FREQUENCIES
from app.utils.validators import parse_date, parse_positive_amount

recurring_bp = Blueprint("recurring", __name__)


@recurring_bp.route("/recurring", methods=["GET", "POST"])
@login_required
def index():
    """Display and create recurring income/expense rules."""
    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        tx_type = (request.form.get("type") or "").strip().lower()
        amount = parse_positive_amount(request.form.get("amount"))
        frequency = (request.form.get("frequency") or "").strip().lower()
        start_date = parse_date(request.form.get("start_date"))
        payment_method = (request.form.get("payment_method") or "Bank Transfer").strip()
        description = (request.form.get("description") or "").strip()

        try:
            category_id = int(request.form.get("category_id") or 0)
        except ValueError:
            category_id = 0

        if not title:
            flash("Title is required.", "danger")
            return redirect(url_for("recurring.index"))
        if tx_type not in ("income", "expense"):
            flash("Invalid transaction type.", "danger")
            return redirect(url_for("recurring.index"))
        if amount is None:
            flash("Please enter a valid positive amount.", "danger")
            return redirect(url_for("recurring.index"))
        if frequency not in RECURRING_FREQUENCIES:
            flash("Invalid frequency selected.", "danger")
            return redirect(url_for("recurring.index"))
        if start_date is None:
            flash("Please provide a valid start date.", "danger")
            return redirect(url_for("recurring.index"))

        category = get_accessible_category(current_user.id, category_id)
        if not category or category.type != tx_type:
            flash("Selected category does not match transaction type.", "danger")
            return redirect(url_for("recurring.index"))

        rule = RecurringTransaction(
            user_id=current_user.id,
            category_id=category.id,
            title=title[:150],
            amount=amount,
            type=tx_type,
            payment_method=payment_method[:50] or "Bank Transfer",
            frequency=frequency,
            start_date=start_date,
            next_run_date=start_date,
            description=description or None,
            is_active=True,
        )
        db.session.add(rule)
        db.session.commit()

        process_due_recurring(current_user)
        flash("Recurring transaction rule created.", "success")
        return redirect(url_for("recurring.index"))

    rules = (
        RecurringTransaction.query.filter_by(user_id=current_user.id)
        .order_by(RecurringTransaction.is_active.desc(), RecurringTransaction.next_run_date.asc())
        .all()
    )
    categories = get_user_categories(current_user.id)
    return render_template(
        "recurring/index.html",
        rules=rules,
        categories=categories,
        payment_methods=PAYMENT_METHODS,
        frequencies=RECURRING_FREQUENCIES,
        today=date.today().isoformat(),
    )


@recurring_bp.route("/recurring/<int:rule_id>/toggle", methods=["POST"])
@login_required
def toggle(rule_id: int):
    """Pause or resume a recurring transaction rule."""
    rule = RecurringTransaction.query.filter_by(
        id=rule_id, user_id=current_user.id
    ).first()
    if not rule:
        flash("Recurring rule not found.", "danger")
        return redirect(url_for("recurring.index"))

    rule.is_active = not rule.is_active
    db.session.commit()
    state = "resumed" if rule.is_active else "paused"
    flash(f"Recurring rule {state}.", "info")
    return redirect(url_for("recurring.index"))


@recurring_bp.route("/recurring/<int:rule_id>/delete", methods=["POST"])
@login_required
def delete(rule_id: int):
    """Delete a recurring transaction rule."""
    rule = RecurringTransaction.query.filter_by(
        id=rule_id, user_id=current_user.id
    ).first()
    if not rule:
        flash("Recurring rule not found.", "danger")
        return redirect(url_for("recurring.index"))

    db.session.delete(rule)
    db.session.commit()
    flash("Recurring rule deleted.", "info")
    return redirect(url_for("recurring.index"))
