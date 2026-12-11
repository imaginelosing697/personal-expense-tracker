from datetime import date, timedelta

from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user, login_required

from app.services.finance_service import get_analytics_data
from app.utils.validators import parse_date

analytics_bp = Blueprint("analytics", __name__)


def _resolve_date_range(args) -> tuple[date, date]:
    """Resolve start_date and end_date from query params, defaulting to last 90 days."""
    today = date.today()
    default_start = today - timedelta(days=89)
    start_date = parse_date(args.get("start_date")) or default_start
    end_date = parse_date(args.get("end_date")) or today
    if start_date > end_date:
        start_date, end_date = end_date, start_date
    return start_date, end_date


@analytics_bp.route("/analytics")
@login_required
def index():
    """Render the dedicated financial analytics page."""
    start_date, end_date = _resolve_date_range(request.args)
    data = get_analytics_data(current_user.id, start_date, end_date)
    return render_template(
        "analytics/index.html",
        data=data,
        start_date=start_date.isoformat(),
        end_date=end_date.isoformat(),
    )


@analytics_bp.route("/api/analytics")
@login_required
def api_data():
    """Return JSON analytics datasets for Chart.js visualizations."""
    start_date, end_date = _resolve_date_range(request.args)
    data = get_analytics_data(current_user.id, start_date, end_date)
    return jsonify(data)
