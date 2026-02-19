import re
from decimal import Decimal, InvalidOperation

from src.models import TransactionType


def parse_amount(raw: str) -> Decimal:
    """Parse an amount string into a signed Decimal.

    Handles formats: "$1,234.56", "-1234.56", "($1,234.56)", "1234.56"
    Parentheses indicate negative (accounting convention).
    """
    raw = raw.strip()

    # Detect parentheses = negative
    is_negative = raw.startswith("(") and raw.endswith(")")
    if is_negative:
        raw = raw[1:-1]

    # Strip currency symbols, commas, whitespace
    raw = re.sub(r"[$ ,]", "", raw)

    if not raw:
        raise ValueError("Empty amount string")

    try:
        amount = Decimal(raw)
    except InvalidOperation:
        raise ValueError(f"Cannot parse amount: '{raw}'")

    if is_negative:
        amount = -amount

    return amount


def classify_transaction(
    amount: Decimal, sign_convention: str
) -> tuple[Decimal, TransactionType]:
    """Convert a signed amount into (positive_amount, transaction_type).

    sign_convention:
        "negative_is_debit" - negative = money out (most bank statements)
        "positive_is_debit" - positive = money out (Amex credit cards)
    """
    if sign_convention == "negative_is_debit":
        if amount < 0:
            return abs(amount), TransactionType.DEBIT
        else:
            return amount, TransactionType.CREDIT
    elif sign_convention == "positive_is_debit":
        if amount > 0:
            return amount, TransactionType.DEBIT
        else:
            return abs(amount), TransactionType.CREDIT
    else:
        raise ValueError(f"Unknown sign convention: '{sign_convention}'")
