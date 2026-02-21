from datetime import date
from decimal import Decimal

from src.dedup.detector import detect_duplicates
from src.models import Transaction, TransactionType


def _make_txn(**kwargs):
    defaults = {
        "date": date(2025, 1, 10),
        "description": "STARBUCKS",
        "amount": Decimal("5.75"),
        "type": TransactionType.DEBIT,
        "account_name": "chase_checking",
        "source_file": "test.csv",
    }
    defaults.update(kwargs)
    return Transaction(**defaults)


def test_no_duplicates():
    txns = [
        _make_txn(description="STARBUCKS"),
        _make_txn(description="AMAZON.COM"),
    ]
    result = detect_duplicates(txns)
    assert not any(t.is_duplicate for t in result)


def test_exact_duplicate_flags_second():
    txns = [
        _make_txn(),
        _make_txn(),
    ]
    result = detect_duplicates(txns)
    assert result[0].is_duplicate is False
    assert result[1].is_duplicate is True


def test_triple_duplicate():
    txns = [_make_txn(), _make_txn(), _make_txn()]
    result = detect_duplicates(txns)
    assert result[0].is_duplicate is False
    assert result[1].is_duplicate is True
    assert result[2].is_duplicate is True


def test_different_date_not_duplicate():
    txns = [
        _make_txn(date=date(2025, 1, 10)),
        _make_txn(date=date(2025, 1, 11)),
    ]
    result = detect_duplicates(txns)
    assert not any(t.is_duplicate for t in result)


def test_different_amount_not_duplicate():
    txns = [
        _make_txn(amount=Decimal("5.75")),
        _make_txn(amount=Decimal("10.00")),
    ]
    result = detect_duplicates(txns)
    assert not any(t.is_duplicate for t in result)


def test_different_description_not_duplicate():
    txns = [
        _make_txn(description="STARBUCKS"),
        _make_txn(description="PEET'S COFFEE"),
    ]
    result = detect_duplicates(txns)
    assert not any(t.is_duplicate for t in result)


def test_case_insensitive_matching():
    txns = [
        _make_txn(description="Starbucks"),
        _make_txn(description="STARBUCKS"),
    ]
    result = detect_duplicates(txns)
    assert result[1].is_duplicate is True
