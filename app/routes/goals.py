from datetime import date
from decimal import Decimal

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models.savings_goal import SavingsGoal
from app.services.notification_service import create_notification_once
from app.utils.formatters import format_currency
from app.utils.validators import (
    parse_date,
    parse_non_negative_amount,
    parse_positive_amount,
)

goals_bp = Blueprint("goals", __name__)


@goals_bp.route("/goals", methods=["GET", "POST"])
@login_required
def index():
    """Display and create personal savings goals."""
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        target_amount = parse_positive_amount(request.form.get("target_amount"))
        current_amount = parse_non_negative_amount(
            request.form.get("current_amount") or "0"
        )
        target_date = parse_date(request.form.get("target_date"))

        if not name:
            flash("Goal name is required.", "danger")
            return redirect(url_for("goals.index"))
        if target_amount is None:
            flash("Please enter a valid positive target amount.", "danger")
            return redirect(url_for("goals.index"))
        if current_amount is None:
            flash("Initial saved amount cannot be negative.", "danger")
            return redirect(url_for("goals.index"))
        if target_date is None:
            flash("Please select a valid target completion date.", "danger")
            return redirect(url_for("goals.index"))

        status = "completed" if current_amount >= target_amount else "in_progress"
        goal = SavingsGoal(
            user_id=current_user.id,
            name=name[:150],
            target_amount=target_amount,
            current_amount=current_amount,
            target_date=target_date,
            status=status,
        )
        db.session.add(goal)
        db.session.commit()

        if status == "completed" and current_user.notify_goal_completed:
            create_notification_once(
                user_id=current_user.id,
                notif_type="goal_completed",
                title="Savings Goal Completed!",
                message=f"Congratulations! You reached your goal '{goal.name}' ({format_currency(goal.target_amount, current_user.currency)}).",
                reference_key=f"goal_completed_{goal.id}",
            )

        flash("Savings goal created.", "success")
        return redirect(url_for("goals.index"))

    goals = (
        SavingsGoal.query.filter_by(user_id=current_user.id)
        .order_by(SavingsGoal.status.asc(), SavingsGoal.target_date.asc())
        .all()
    )
    return render_template("goals/index.html", goals=goals, today=date.today().isoformat())


@goals_bp.route("/goals/<int:goal_id>/contribute", methods=["POST"])
@login_required
def contribute(goal_id: int):
    """Add funds toward an existing savings goal."""
    goal = SavingsGoal.query.filter_by(id=goal_id, user_id=current_user.id).first()
    if not goal:
        flash("Savings goal not found.", "danger")
        return redirect(url_for("goals.index"))

    addition = parse_positive_amount(request.form.get("amount"))
    if addition is None:
        flash("Please enter a valid positive contribution amount.", "danger")
        return redirect(url_for("goals.index"))

    goal.current_amount = Decimal(goal.current_amount) + addition
    if goal.current_amount >= goal.target_amount:
        goal.status = "completed"
        if current_user.notify_goal_completed:
            create_notification_once(
                user_id=current_user.id,
                notif_type="goal_completed",
                title="Savings Goal Completed!",
                message=f"You completed your savings goal '{goal.name}'!",
                reference_key=f"goal_completed_{goal.id}",
            )

    db.session.commit()
    flash("Savings goal updated.", "success")
    return redirect(url_for("goals.index"))


@goals_bp.route("/goals/<int:goal_id>/delete", methods=["POST"])
@login_required
def delete(goal_id: int):
    """Delete a savings goal belonging to the current user."""
    goal = SavingsGoal.query.filter_by(id=goal_id, user_id=current_user.id).first()
    if not goal:
        flash("Savings goal not found.", "danger")
        return redirect(url_for("goals.index"))

    db.session.delete(goal)
    db.session.commit()
    flash("Savings goal deleted.", "info")
    return redirect(url_for("goals.index"))
