from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum


class TransactionType(str, Enum):
    DEBIT = "debit"
    CREDIT = "credit"


@dataclass
class Transaction:
    date: date
    description: str
    amount: Decimal  # Always positive
    type: TransactionType
    account_name: str
    source_file: str
    category: str = ""
    is_duplicate: bool = False


@dataclass
class ParseError:
    """A parsing error captured during statement processing."""

    source_file: str
    account_name: str
    error: str
    page: int | None = None
    row: int | None = None
