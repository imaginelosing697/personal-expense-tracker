from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models.budget import Budget
from app.services.budget_service import evaluate_budgets_and_notify, get_budget_summary
from app.services.category_service import get_accessible_category, get_user_categories
from app.utils.validators import parse_positive_amount

budgets_bp = Blueprint("budgets", __name__)


@budgets_bp.route("/budgets", methods=["GET", "POST"])
@login_required
def index():
    """Display and manage overall and category-wise monthly budgets."""
    today = date.today()
    month = request.args.get("month", today.month, type=int)
    year = request.args.get("year", today.year, type=int)

    if request.method == "POST":
        month = request.form.get("month", today.month, type=int)
        year = request.form.get("year", today.year, type=int)
        raw_cat_id = request.form.get("category_id") or ""
        amount = parse_positive_amount(request.form.get("amount"))

        if month < 1 or month > 12 or year < 2000 or year > 2100:
            flash("Invalid month or year selected.", "danger")
            return redirect(url_for("budgets.index"))

        if amount is None:
            flash("Please enter a valid positive budget amount.", "danger")
            return redirect(url_for("budgets.index", month=month, year=year))

        category_id = None
        if raw_cat_id.strip():
            try:
                cid = int(raw_cat_id)
            except ValueError:
                cid = 0
            cat = get_accessible_category(current_user.id, cid)
            if not cat or cat.type != "expense":
                flash("Selected expense category is invalid.", "danger")
                return redirect(url_for("budgets.index", month=month, year=year))
            category_id = cat.id

        existing = Budget.query.filter_by(
            user_id=current_user.id,
            category_id=category_id,
            month=month,
            year=year,
        ).first()

        if existing:
            existing.amount = amount
            flash("Budget updated successfully.", "success")
        else:
            db.session.add(
                Budget(
                    user_id=current_user.id,
                    category_id=category_id,
                    month=month,
                    year=year,
                    amount=amount,
                )
            )
            flash("Budget saved successfully.", "success")

        db.session.commit()
        evaluate_budgets_and_notify(current_user, month, year)
        return redirect(url_for("budgets.index", month=month, year=year))

    summary = get_budget_summary(current_user.id, month, year)
    expense_categories = get_user_categories(current_user.id, cat_type="expense")
    return render_template(
        "budgets/index.html",
        summary=summary,
        expense_categories=expense_categories,
        month=month,
        year=year,
    )


@budgets_bp.route("/budgets/<int:budget_id>/delete", methods=["POST"])
@login_required
def delete(budget_id: int):
    """Delete a budget belonging to the current user."""
    budget = Budget.query.filter_by(id=budget_id, user_id=current_user.id).first()
    if not budget:
        flash("Budget not found.", "danger")
        return redirect(url_for("budgets.index"))

    month, year = budget.month, budget.year
    db.session.delete(budget)
    db.session.commit()
    flash("Budget removed.", "info")
    return redirect(url_for("budgets.index", month=month, year=year))
