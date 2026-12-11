import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def is_valid_email(email: str) -> bool:
    """Return True if the email address matches standard syntax."""
    return bool(email and EMAIL_REGEX.match(email.strip()))


def validate_password_strength(password: str) -> tuple[bool, str]:
    """Validate password length and complexity requirements."""
    if not password or len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not any(ch.isdigit() for ch in password):
        return False, "Password must contain at least one number."
    if not any(ch.isalpha() for ch in password):
        return False, "Password must contain at least one letter."
    return True, ""


def parse_positive_amount(raw_value: str | float | int) -> Decimal | None:
    """Parse a positive Decimal monetary amount, returning None if invalid."""
    try:
        amount = Decimal(str(raw_value).strip())
    except (InvalidOperation, AttributeError, ValueError):
        return None
    if amount <= 0 or amount > Decimal("9999999999.99"):
        return None
    return amount.quantize(Decimal("0.01"))


def parse_non_negative_amount(raw_value: str | float | int) -> Decimal | None:
    """Parse a non-negative Decimal monetary amount, returning None if invalid."""
    try:
        amount = Decimal(str(raw_value).strip())
    except (InvalidOperation, AttributeError, ValueError):
        return None
    if amount < 0 or amount > Decimal("9999999999.99"):
        return None
    return amount.quantize(Decimal("0.01"))


def parse_date(raw_date: str | None) -> date | None:
    """Parse YYYY-MM-DD date string safely."""
    if not raw_date:
        return None
    try:
        return datetime.strptime(raw_date.strip(), "%Y-%m-%d").date()
    except ValueError:
        return None
