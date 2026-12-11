from datetime import date

from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user, login_required

from app.extensions import db
from app.models.category import Category
from app.models.transaction import Transaction
from app.services.budget_service import evaluate_budgets_and_notify
from app.services.category_service import get_accessible_category, get_user_categories
from app.utils.constants import PAYMENT_METHODS
from app.utils.validators import parse_date, parse_positive_amount

transactions_bp = Blueprint("transactions", __name__)


def _query_user_transactions(user_id: int, args) -> list[Transaction]:
    """Filter and sort transactions strictly scoped to the given user."""
    query = Transaction.query.filter_by(user_id=user_id)

    search = (args.get("search") or "").strip()
    if search:
        query = query.filter(Transaction.title.ilike(f"%{search}%"))

    tx_type = args.get("type")
    if tx_type in ("income", "expense"):
        query = query.filter(Transaction.type == tx_type)

    category_id = args.get("category_id", type=int)
    if category_id:
        query = query.filter(Transaction.category_id == category_id)

    start_date = parse_date(args.get("start_date"))
    if start_date:
        query = query.filter(Transaction.transaction_date >= start_date)

    end_date = parse_date(args.get("end_date"))
    if end_date:
        query = query.filter(Transaction.transaction_date <= end_date)

    sort_by = args.get("sort_by", "date")
    sort_dir = args.get("sort_dir", "desc")
    sort_col = (
        Transaction.amount if sort_by == "amount" else Transaction.transaction_date
    )
    if sort_dir == "asc":
        query = query.order_by(sort_col.asc(), Transaction.id.asc())
    else:
        query = query.order_by(sort_col.desc(), Transaction.id.desc())

    return query.all()


@transactions_bp.route("/transactions")
@login_required
def index():
    """Render the transaction management page with search and filters."""
    categories = get_user_categories(current_user.id)
    transactions = _query_user_transactions(current_user.id, request.args)
    return render_template(
        "transactions/index.html",
        transactions=transactions,
        categories=categories,
        payment_methods=PAYMENT_METHODS,
        today=date.today().isoformat(),
        filters=request.args,
    )


@transactions_bp.route("/api/transactions", methods=["GET"])
@login_required
def api_list():
    """Return filtered and sorted user transactions as JSON."""
    items = _query_user_transactions(current_user.id, request.args)
    return jsonify({"transactions": [t.to_dict() for t in items]})


@transactions_bp.route("/api/transactions", methods=["POST"])
@login_required
def api_create():
    """Create a new income or expense transaction after server-side validation."""
    data = request.get_json(silent=True) or request.form
    title = (data.get("title") or "").strip()
    tx_type = (data.get("type") or "").strip().lower()
    amount = parse_positive_amount(data.get("amount"))
    tx_date = parse_date(data.get("transaction_date"))
    payment_method = (data.get("payment_method") or "Cash").strip()
    description = (data.get("description") or "").strip()
    notes = (data.get("notes") or "").strip()

    try:
        category_id = int(data.get("category_id") or 0)
    except (TypeError, ValueError):
        category_id = 0

    if not title:
        return jsonify({"error": "Transaction title is required."}), 400
    if tx_type not in ("income", "expense"):
        return jsonify({"error": "Transaction type must be income or expense."}), 400
    if amount is None:
        return jsonify({"error": "Please enter a valid positive amount."}), 400
    if tx_date is None:
        return jsonify({"error": "Please provide a valid date (YYYY-MM-DD)."}), 400

    category = get_accessible_category(current_user.id, category_id)
    if not category or category.type != tx_type:
        return jsonify({"error": "Selected category is invalid for this type."}), 400

    tx = Transaction(
        user_id=current_user.id,
        category_id=category.id,
        title=title[:150],
        amount=amount,
        type=tx_type,
        transaction_date=tx_date,
        payment_method=payment_method[:50] or "Cash",
        description=description[:500] or None,
        notes=notes or None,
    )
    db.session.add(tx)
    db.session.commit()

    if tx.type == "expense":
        evaluate_budgets_and_notify(current_user, tx.transaction_date.month, tx.transaction_date.year)

    return jsonify({"message": "Transaction added.", "transaction": tx.to_dict()}), 201


@transactions_bp.route("/api/transactions/<int:tx_id>", methods=["PUT"])
@login_required
def api_update(tx_id: int):
    """Update an existing transaction owned by the current user."""
    tx = Transaction.query.filter_by(id=tx_id, user_id=current_user.id).first()
    if not tx:
        return jsonify({"error": "Transaction not found."}), 404

    data = request.get_json(silent=True) or request.form
    title = (data.get("title") or "").strip()
    tx_type = (data.get("type") or "").strip().lower()
    amount = parse_positive_amount(data.get("amount"))
    tx_date = parse_date(data.get("transaction_date"))
    payment_method = (data.get("payment_method") or "Cash").strip()
    description = (data.get("description") or "").strip()
    notes = (data.get("notes") or "").strip()

    try:
        category_id = int(data.get("category_id") or 0)
    except (TypeError, ValueError):
        category_id = 0

    if not title:
        return jsonify({"error": "Transaction title is required."}), 400
    if tx_type not in ("income", "expense"):
        return jsonify({"error": "Transaction type must be income or expense."}), 400
    if amount is None:
        return jsonify({"error": "Please enter a valid positive amount."}), 400
    if tx_date is None:
        return jsonify({"error": "Please provide a valid date (YYYY-MM-DD)."}), 400

    category = get_accessible_category(current_user.id, category_id)
    if not category or category.type != tx_type:
        return jsonify({"error": "Selected category is invalid for this type."}), 400

    tx.title = title[:150]
    tx.type = tx_type
    tx.amount = amount
    tx.transaction_date = tx_date
    tx.category_id = category.id
    tx.payment_method = payment_method[:50] or "Cash"
    tx.description = description[:500] or None
    tx.notes = notes or None
    db.session.commit()

    if tx.type == "expense":
        evaluate_budgets_and_notify(current_user, tx.transaction_date.month, tx.transaction_date.year)

    return jsonify({"message": "Transaction updated.", "transaction": tx.to_dict()})


@transactions_bp.route("/api/transactions/<int:tx_id>", methods=["DELETE"])
@login_required
def api_delete(tx_id: int):
    """Delete a transaction owned by the current user."""
    tx = Transaction.query.filter_by(id=tx_id, user_id=current_user.id).first()
    if not tx:
        return jsonify({"error": "Transaction not found."}), 404

    db.session.delete(tx)
    db.session.commit()
    return jsonify({"message": "Transaction deleted."})


@transactions_bp.route("/api/categories", methods=["POST"])
@login_required
def api_create_category():
    """Allow users to create custom income or expense categories."""
    data = request.get_json(silent=True) or request.form
    name = (data.get("name") or "").strip()
    cat_type = (data.get("type") or "").strip().lower()
    icon = (data.get("icon") or "fa-tag").strip()
    color = (data.get("color") or "#4f46e5").strip()

    if not name or len(name) > 80:
        return jsonify({"error": "Category name must be between 1 and 80 characters."}), 400
    if cat_type not in ("income", "expense"):
        return jsonify({"error": "Category type must be income or expense."}), 400

    cat = Category(
        user_id=current_user.id,
        name=name,
        type=cat_type,
        icon=icon[:60],
        color=color[:20],
        is_custom=True,
    )
    db.session.add(cat)
    db.session.commit()
    return jsonify({"message": "Custom category created.", "category": cat.to_dict()}), 201
