from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required, logout_user

from app.extensions import db
from app.models.notification import Notification
from app.utils.constants import CURRENCIES
from app.utils.validators import is_valid_email, validate_password_strength

settings_bp = Blueprint("settings", __name__)


@settings_bp.route("/settings")
@login_required
def index():
    """Render user profile, preferences, security, and account management page."""
    return render_template("settings/index.html", currencies=CURRENCIES)


@settings_bp.route("/settings/profile", methods=["POST"])
@login_required
def update_profile():
    """Update user's full name and email."""
    full_name = (request.form.get("full_name") or "").strip()
    email = (request.form.get("email") or "").strip().lower()

    if not full_name or len(full_name) < 2:
        flash("Full name must be at least 2 characters.", "danger")
        return redirect(url_for("settings.index"))
    if not is_valid_email(email):
        flash("Please enter a valid email address.", "danger")
        return redirect(url_for("settings.index"))

    from app.models.user import User

    existing = User.query.filter(User.email == email, User.id != current_user.id).first()
    if existing:
        flash("That email address is already in use.", "danger")
        return redirect(url_for("settings.index"))

    current_user.full_name = full_name[:120]
    current_user.email = email[:180]
    db.session.commit()
    flash("Profile updated successfully.", "success")
    return redirect(url_for("settings.index"))


@settings_bp.route("/settings/password", methods=["POST"])
@login_required
def change_password():
    """Verify current password and update to a new hashed password."""
    current_pw = request.form.get("current_password") or ""
    new_pw = request.form.get("new_password") or ""
    confirm_pw = request.form.get("confirm_password") or ""

    if not current_user.check_password(current_pw):
        flash("Current password is incorrect.", "danger")
        return redirect(url_for("settings.index"))

    is_strong, err_msg = validate_password_strength(new_pw)
    if not is_strong:
        flash(err_msg, "danger")
        return redirect(url_for("settings.index"))

    if new_pw != confirm_pw:
        flash("New passwords do not match.", "danger")
        return redirect(url_for("settings.index"))

    current_user.set_password(new_pw)
    db.session.commit()
    flash("Password changed successfully.", "success")
    return redirect(url_for("settings.index"))


@settings_bp.route("/settings/preferences", methods=["POST"])
@login_required
def update_preferences():
    """Update currency, theme, and notification preferences."""
    currency = (request.form.get("currency") or "INR").upper()
    theme = (request.form.get("theme") or "light").lower()

    if currency in CURRENCIES:
        current_user.currency = currency
    if theme in ("light", "dark"):
        current_user.theme = theme

    current_user.notify_budget_warning = bool(request.form.get("notify_budget_warning"))
    current_user.notify_budget_exceeded = bool(request.form.get("notify_budget_exceeded"))
    current_user.notify_goal_completed = bool(request.form.get("notify_goal_completed"))
    current_user.notify_recurring = bool(request.form.get("notify_recurring"))
    db.session.commit()
    flash("Preferences saved.", "success")
    return redirect(url_for("settings.index"))


@settings_bp.route("/api/settings/theme", methods=["POST"])
@login_required
def api_toggle_theme():
    """Persist light/dark theme preference asynchronously."""
    data = request.get_json(silent=True) or {}
    theme = (data.get("theme") or "").lower()
    if theme not in ("light", "dark"):
        return jsonify({"error": "Invalid theme."}), 400
    current_user.theme = theme
    db.session.commit()
    return jsonify({"theme": theme})


@settings_bp.route("/api/notifications/read-all", methods=["POST"])
@login_required
def api_mark_notifications_read():
    """Mark all notifications for the current user as read."""
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update(
        {"is_read": True}
    )
    db.session.commit()
    return jsonify({"status": "ok"})


@settings_bp.route("/settings/account/delete", methods=["POST"])
@login_required
def delete_account():
    """Permanently delete the user account and all associated financial data."""
    password = request.form.get("confirm_password") or ""
    if not current_user.check_password(password):
        flash("Password verification failed. Account was not deleted.", "danger")
        return redirect(url_for("settings.index"))

    user = current_user._get_current_object()
    logout_user()
    db.session.delete(user)
    db.session.commit()
    flash("Your account and all financial data have been permanently deleted.", "info")
    return redirect(url_for("auth.register"))
