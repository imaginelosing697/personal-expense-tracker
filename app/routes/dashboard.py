from datetime import date

from flask import Blueprint, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.services.category_service import get_user_categories
from app.services.finance_service import get_dashboard_summary
from app.services.recurring_service import process_due_recurring
from app.utils.constants import PAYMENT_METHODS

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
def root():
    """Redirect root URL to dashboard if authenticated, otherwise login."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    return redirect(url_for("auth.login"))


@dashboard_bp.route("/dashboard")
@login_required
def index():
    """Render the main financial dashboard."""
    process_due_recurring(current_user)
    today = date.today()
    month = request.args.get("month", today.month, type=int)
    year = request.args.get("year", today.year, type=int)
    if month < 1 or month > 12:
        month = today.month

    summary = get_dashboard_summary(current_user.id, month, year)
    categories = get_user_categories(current_user.id)
    return render_template(
        "dashboard/index.html",
        summary=summary,
        month=month,
        year=year,
        today=today.isoformat(),
        categories=categories,
        payment_methods=PAYMENT_METHODS,
    )


@dashboard_bp.route("/api/dashboard")
@login_required
def api_summary():
    """Return JSON dashboard metrics and chart datasets for live UI updates."""
    today = date.today()
    month = request.args.get("month", today.month, type=int)
    year = request.args.get("year", today.year, type=int)
    if month < 1 or month > 12:
        month = today.month

    summary = get_dashboard_summary(current_user.id, month, year)
    return jsonify(summary)
