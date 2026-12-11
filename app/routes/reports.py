import csv
import io
from collections import defaultdict
from datetime import date

from flask import Blueprint, Response, render_template, request
from flask_login import current_user, login_required
from sqlalchemy import extract

from app.models.transaction import Transaction

reports_bp = Blueprint("reports", __name__)


@reports_bp.route("/reports")
@login_required
def index():
    """Render monthly/yearly financial summary and category-wise reports."""
    today = date.today()
    period = request.args.get("period", "monthly")
    month = request.args.get("month", today.month, type=int)
    year = request.args.get("year", today.year, type=int)

    query = Transaction.query.filter(
        Transaction.user_id == current_user.id,
        extract("year", Transaction.transaction_date) == year,
    )
    if period == "monthly":
        query = query.filter(extract("month", Transaction.transaction_date) == month)

    transactions = query.order_by(Transaction.transaction_date.desc()).all()

    total_income = sum(float(t.amount) for t in transactions if t.type == "income")
    total_expenses = sum(float(t.amount) for t in transactions if t.type == "expense")
    net_savings = round(total_income - total_expenses, 2)

    cat_summary = defaultdict(lambda: {"income": 0.0, "expense": 0.0})
    for t in transactions:
        cat_name = t.category.name if t.category else "Other"
        cat_summary[cat_name][t.type] += float(t.amount)

    return render_template(
        "reports/index.html",
        period=period,
        month=month,
        year=year,
        transactions=transactions,
        total_income=round(total_income, 2),
        total_expenses=round(total_expenses, 2),
        net_savings=net_savings,
        cat_summary=dict(cat_summary),
    )


@reports_bp.route("/reports/export/csv")
@login_required
def export_csv():
    """Export user transactions for the selected period as a downloadable CSV."""
    today = date.today()
    period = request.args.get("period", "all")
    month = request.args.get("month", today.month, type=int)
    year = request.args.get("year", today.year, type=int)

    query = Transaction.query.filter_by(user_id=current_user.id)
    if period in ("monthly", "yearly"):
        query = query.filter(extract("year", Transaction.transaction_date) == year)
    if period == "monthly":
        query = query.filter(extract("month", Transaction.transaction_date) == month)

    transactions = query.order_by(Transaction.transaction_date.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        ["Date", "Title", "Type", "Category", "Amount", "Payment Method", "Description", "Notes"]
    )
    for t in transactions:
        writer.writerow(
            [
                t.transaction_date.isoformat(),
                t.title,
                t.type.title(),
                t.category.name if t.category else "Other",
                f"{float(t.amount):.2f}",
                t.payment_method,
                t.description or "",
                t.notes or "",
            ]
        )

    filename = f"expense_tracker_{period}_{year}.csv"
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
