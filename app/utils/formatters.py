from decimal import Decimal

from app.utils.constants import CURRENCIES


def get_currency_symbol(currency_code: str = "INR") -> str:
    """Return currency symbol for a given ISO code, defaulting to ₹."""
    return CURRENCIES.get(currency_code, CURRENCIES["INR"])["symbol"]


def format_currency(amount: float | Decimal | int, currency_code: str = "INR") -> str:
    """Format a numeric amount with the user's currency symbol."""
    symbol = get_currency_symbol(currency_code)
    value = float(amount or 0)
    sign = "-" if value < 0 else ""
    return f"{sign}{symbol}{abs(value):,.2f}"
