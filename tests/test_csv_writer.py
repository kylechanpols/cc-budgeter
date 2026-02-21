import csv
from datetime import date
from decimal import Decimal

from src.models import Transaction, TransactionType
from src.output.csv_writer import write_transactions


def _make_txn(**kwargs):
    defaults = {
        "date": date(2025, 1, 5),
        "description": "TEST MERCHANT",
        "amount": Decimal("50.00"),
        "type": TransactionType.DEBIT,
        "account_name": "test_account",
        "source_file": "test.csv",
    }
    defaults.update(kwargs)
    return Transaction(**defaults)


def test_write_creates_file(tmp_path):
    output = tmp_path / "output" / "transactions.csv"
    write_transactions([_make_txn()], output)
    assert output.exists()


def test_write_correct_columns(tmp_path):
    output = tmp_path / "out.csv"
    write_transactions([_make_txn()], output)
    with open(output) as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == [
            "date", "description", "amount", "signed_amount", "type",
            "account_name", "source_file", "category", "duplicate",
        ]


def test_write_formats_correctly(tmp_path):
    output = tmp_path / "out.csv"
    txn = _make_txn(
        date=date(2025, 1, 15),
        description="AMAZON.COM",
        amount=Decimal("45.99"),
        type=TransactionType.DEBIT,
    )
    write_transactions([txn], output)
    with open(output) as f:
        reader = csv.DictReader(f)
        row = next(reader)
        assert row["date"] == "2025-01-15"
        assert row["amount"] == "45.99"
        assert row["signed_amount"] == "-45.99"
        assert row["type"] == "debit"
        assert row["duplicate"] == "false"
        assert row["category"] == ""


def test_write_sorts_by_date(tmp_path):
    output = tmp_path / "out.csv"
    txns = [
        _make_txn(date=date(2025, 1, 20)),
        _make_txn(date=date(2025, 1, 5)),
        _make_txn(date=date(2025, 1, 10)),
    ]
    write_transactions(txns, output)
    with open(output) as f:
        reader = csv.DictReader(f)
        dates = [row["date"] for row in reader]
        assert dates == ["2025-01-05", "2025-01-10", "2025-01-20"]


def test_write_empty_list(tmp_path):
    output = tmp_path / "out.csv"
    write_transactions([], output)
    with open(output) as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        assert rows == []


def test_write_signed_amount_credit(tmp_path):
    output = tmp_path / "out.csv"
    txn = _make_txn(amount=Decimal("3500.00"), type=TransactionType.CREDIT)
    write_transactions([txn], output)
    with open(output) as f:
        reader = csv.DictReader(f)
        row = next(reader)
        assert row["amount"] == "3500.00"
        assert row["signed_amount"] == "3500.00"


def test_write_duplicate_flag(tmp_path):
    output = tmp_path / "out.csv"
    txn = _make_txn(is_duplicate=True)
    write_transactions([txn], output)
    with open(output) as f:
        reader = csv.DictReader(f)
        row = next(reader)
        assert row["duplicate"] == "true"
