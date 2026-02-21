from datetime import date
from decimal import Decimal

from src.models import Transaction, TransactionType


def test_transaction_type_values():
    assert TransactionType.DEBIT.value == "debit"
    assert TransactionType.CREDIT.value == "credit"


def test_transaction_creation():
    txn = Transaction(
        date=date(2025, 1, 5),
        description="PAYROLL DEPOSIT",
        amount=Decimal("3500.00"),
        type=TransactionType.CREDIT,
        account_name="chase_checking",
        source_file="chase_jan2025.csv",
    )
    assert txn.date == date(2025, 1, 5)
    assert txn.amount == Decimal("3500.00")
    assert txn.type == TransactionType.CREDIT
    assert txn.category == ""
    assert txn.is_duplicate is False


def test_transaction_defaults():
    txn = Transaction(
        date=date(2025, 1, 1),
        description="TEST",
        amount=Decimal("10.00"),
        type=TransactionType.DEBIT,
        account_name="test",
        source_file="test.csv",
    )
    assert txn.category == ""
    assert txn.is_duplicate is False
