import calendar
from collections import defaultdict
from datetime import date, timedelta

from sqlalchemy import extract, func

from app.extensions import db
from app.models.category import Category
from app.models.transaction import Transaction
from app.services.budget_service import get_budget_summary


def _sum_transactions(
    user_id: int,
    tx_type: str,
    month: int | None = None,
    year: int | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> float:
    """Sum transaction amounts for a user with optional period filters."""
    query = db.session.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
        Transaction.user_id == user_id,
        Transaction.type == tx_type,
    )
    if month is not None:
        query = query.filter(extract("month", Transaction.transaction_date) == month)
    if year is not None:
        query = query.filter(extract("year", Transaction.transaction_date) == year)
    if start_date is not None:
        query = query.filter(Transaction.transaction_date >= start_date)
    if end_date is not None:
        query = query.filter(Transaction.transaction_date <= end_date)
    return round(float(query.scalar() or 0), 2)


def _shift_month(year: int, month: int, delta: int) -> tuple[int, int]:
    """Shift (year, month) by delta months."""
    total_months = year * 12 + (month - 1) + delta
    return total_months // 12, (total_months % 12) + 1


def get_dashboard_summary(user_id: int, month: int, year: int) -> dict:
    """Build all summary metrics and chart datasets for the main dashboard."""
    all_income = _sum_transactions(user_id, "income")
    all_expenses = _sum_transactions(user_id, "expense")
    total_balance = round(all_income - all_expenses, 2)

    monthly_income = _sum_transactions(user_id, "income", month=month, year=year)
    monthly_expenses = _sum_transactions(user_id, "expense", month=month, year=year)
    monthly_savings = round(monthly_income - monthly_expenses, 2)

    budget_info = get_budget_summary(user_id, month, year)
    overall_budget = budget_info["overall"]
    monthly_budget_amt = overall_budget["amount"] if overall_budget else 0.0
    remaining_budget = overall_budget["remaining"] if overall_budget else 0.0
    budget_utilization = overall_budget["utilization_pct"] if overall_budget else 0.0

    # Last 6 months trend (Income vs Expenses vs Savings)
    trend_labels = []
    trend_income = []
    trend_expenses = []
    trend_savings = []
    for offset in range(-5, 1):
        t_year, t_month = _shift_month(year, month, offset)
        inc = _sum_transactions(user_id, "income", month=t_month, year=t_year)
        exp = _sum_transactions(user_id, "expense", month=t_month, year=t_year)
        trend_labels.append(f"{calendar.month_abbr[t_month]} {t_year}")
        trend_income.append(inc)
        trend_expenses.append(exp)
        trend_savings.append(round(inc - exp, 2))

    # Category-wise expense distribution for selected month
    cat_rows = (
        db.session.query(
            Category.name,
            Category.color,
            func.coalesce(func.sum(Transaction.amount), 0),
        )
        .join(Transaction, Transaction.category_id == Category.id)
        .filter(
            Transaction.user_id == user_id,
            Transaction.type == "expense",
            extract("month", Transaction.transaction_date) == month,
            extract("year", Transaction.transaction_date) == year,
        )
        .group_by(Category.id, Category.name, Category.color)
        .order_by(func.sum(Transaction.amount).desc())
        .all()
    )

    recent_transactions = (
        Transaction.query.filter_by(user_id=user_id)
        .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
        .limit(6)
        .all()
    )

    return {
        "cards": {
            "total_balance": total_balance,
            "total_income": monthly_income,
            "total_expenses": monthly_expenses,
            "total_savings": monthly_savings,
            "monthly_budget": monthly_budget_amt,
            "remaining_budget": remaining_budget,
            "budget_utilization": budget_utilization,
            "budget_status": overall_budget["status"] if overall_budget else "none",
        },
        "charts": {
            "trend_labels": trend_labels,
            "trend_income": trend_income,
            "trend_expenses": trend_expenses,
            "trend_savings": trend_savings,
            "category_labels": [r[0] for r in cat_rows],
            "category_colors": [r[1] for r in cat_rows],
            "category_values": [round(float(r[2]), 2) for r in cat_rows],
        },
        "recent_transactions": [t.to_dict() for t in recent_transactions],
        "budget_summary": budget_info,
    }


def get_analytics_data(user_id: int, start_date: date, end_date: date) -> dict:
    """Compute comprehensive expense and income analytics for a date range."""
    today = date.today()
    week_start = today - timedelta(days=6)

    daily_expenses = _sum_transactions(
        user_id, "expense", start_date=today, end_date=today
    )
    weekly_expenses = _sum_transactions(
        user_id, "expense", start_date=week_start, end_date=today
    )
    monthly_expenses = _sum_transactions(
        user_id, "expense", month=today.month, year=today.year
    )
    yearly_expenses = _sum_transactions(user_id, "expense", year=today.year)

    monthly_income = _sum_transactions(
        user_id, "income", month=today.month, year=today.year
    )
    yearly_income = _sum_transactions(user_id, "income", year=today.year)

    period_transactions = (
        Transaction.query.filter(
            Transaction.user_id == user_id,
            Transaction.transaction_date >= start_date,
            Transaction.transaction_date <= end_date,
        )
        .order_by(Transaction.transaction_date.asc())
        .all()
    )

    period_income = 0.0
    period_expenses = 0.0
    expense_by_cat = defaultdict(lambda: {"amount": 0.0, "color": "#64748b"})
    income_by_cat = defaultdict(lambda: {"amount": 0.0, "color": "#10b981"})
    daily_spend_map = defaultdict(float)
    monthly_comp_map = defaultdict(lambda: {"income": 0.0, "expense": 0.0})

    for tx in period_transactions:
        amt = float(tx.amount)
        cat_name = tx.category.name if tx.category else "Other"
        cat_color = tx.category.color if tx.category else "#64748b"
        month_key = tx.transaction_date.strftime("%Y-%m")

        if tx.type == "expense":
            period_expenses += amt
            expense_by_cat[cat_name]["amount"] += amt
            expense_by_cat[cat_name]["color"] = cat_color
            daily_spend_map[tx.transaction_date.isoformat()] += amt
            monthly_comp_map[month_key]["expense"] += amt
        else:
            period_income += amt
            income_by_cat[cat_name]["amount"] += amt
            income_by_cat[cat_name]["color"] = cat_color
            monthly_comp_map[month_key]["income"] += amt

    num_days = max((end_date - start_date).days + 1, 1)
    avg_daily_spending = round(period_expenses / num_days, 2)

    sorted_exp_cats = sorted(
        expense_by_cat.items(), key=lambda item: item[1]["amount"], reverse=True
    )
    highest_category = (
        {
            "name": sorted_exp_cats[0][0],
            "amount": round(sorted_exp_cats[0][1]["amount"], 2),
        }
        if sorted_exp_cats
        else {"name": "None", "amount": 0.0}
    )

    sorted_inc_cats = sorted(
        income_by_cat.items(), key=lambda item: item[1]["amount"], reverse=True
    )

    sorted_days = sorted(daily_spend_map.keys())
    sorted_months = sorted(monthly_comp_map.keys())
    budget_info = get_budget_summary(user_id, today.month, today.year)

    return {
        "summary": {
            "daily_expenses": daily_expenses,
            "weekly_expenses": weekly_expenses,
            "monthly_expenses": monthly_expenses,
            "yearly_expenses": yearly_expenses,
            "monthly_income": monthly_income,
            "yearly_income": yearly_income,
            "period_income": round(period_income, 2),
            "period_expenses": round(period_expenses, 2),
            "period_savings": round(period_income - period_expenses, 2),
            "avg_daily_spending": avg_daily_spending,
            "highest_category": highest_category,
        },
        "charts": {
            "expense_cat_labels": [k for k, _ in sorted_exp_cats],
            "expense_cat_values": [round(v["amount"], 2) for _, v in sorted_exp_cats],
            "expense_cat_colors": [v["color"] for _, v in sorted_exp_cats],
            "income_cat_labels": [k for k, _ in sorted_inc_cats],
            "income_cat_values": [round(v["amount"], 2) for _, v in sorted_inc_cats],
            "income_cat_colors": [v["color"] for _, v in sorted_inc_cats],
            "daily_labels": sorted_days,
            "daily_values": [round(daily_spend_map[d], 2) for d in sorted_days],
            "monthly_labels": sorted_months,
            "monthly_income": [
                round(monthly_comp_map[m]["income"], 2) for m in sorted_months
            ],
            "monthly_expenses": [
                round(monthly_comp_map[m]["expense"], 2) for m in sorted_months
            ],
            "budget_overall": budget_info["overall"],
        },
    }
