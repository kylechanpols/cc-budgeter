from datetime import date
from decimal import Decimal

import pytest

from src.config import load_config
from src.models import TransactionType
from src.parsers.csv_parser import CsvParser


@pytest.fixture
def parser():
    return CsvParser()


@pytest.fixture
def test_config(test_config_path):
    return load_config(test_config_path)


class TestCsvParserChase:
    def test_parse_chase_transaction_count(self, parser, chase_csv_path, test_config):
        txns = parser.parse(chase_csv_path, "chase_checking", test_config["chase_checking"])
        assert len(txns) == 8

    def test_parse_chase_payroll_deposit(self, parser, chase_csv_path, test_config):
        txns = parser.parse(chase_csv_path, "chase_checking", test_config["chase_checking"])
        payroll = txns[0]
        assert payroll.date == date(2025, 1, 5)
        assert payroll.description == "PAYROLL DEPOSIT"
        assert payroll.amount == Decimal("3500.00")
        assert payroll.type == TransactionType.CREDIT
        assert payroll.account_name == "chase_checking"
        assert payroll.source_file == "chase_jan2025.csv"

    def test_parse_chase_debit(self, parser, chase_csv_path, test_config):
        txns = parser.parse(chase_csv_path, "chase_checking", test_config["chase_checking"])
        amazon = txns[1]
        assert amazon.description == "AMAZON.COM"
        assert amazon.amount == Decimal("45.99")
        assert amazon.type == TransactionType.DEBIT

    def test_parse_chase_quoted_description(self, parser, chase_csv_path, test_config):
        txns = parser.parse(chase_csv_path, "chase_checking", test_config["chase_checking"])
        electric = txns[5]
        assert electric.description == "ELECTRIC COMPANY, INC"
        assert electric.amount == Decimal("120.00")
        assert electric.type == TransactionType.DEBIT

    def test_parse_chase_refund_is_credit(self, parser, chase_csv_path, test_config):
        txns = parser.parse(chase_csv_path, "chase_checking", test_config["chase_checking"])
        refund = txns[7]
        assert refund.description == "REFUND - AMAZON.COM"
        assert refund.amount == Decimal("15.99")
        assert refund.type == TransactionType.CREDIT


class TestCsvParserBofa:
    def test_parse_bofa_transaction_count(self, parser, bofa_csv_path, test_config):
        txns = parser.parse(bofa_csv_path, "bofa_savings", test_config["bofa_savings"])
        assert len(txns) == 3

    def test_parse_bofa_transfer(self, parser, bofa_csv_path, test_config):
        txns = parser.parse(bofa_csv_path, "bofa_savings", test_config["bofa_savings"])
        transfer = txns[0]
        assert transfer.date == date(2025, 1, 7)
        assert transfer.description == "TRANSFER FROM CHECKING"
        assert transfer.amount == Decimal("500.00")
        assert transfer.type == TransactionType.CREDIT

    def test_parse_bofa_withdrawal(self, parser, bofa_csv_path, test_config):
        txns = parser.parse(bofa_csv_path, "bofa_savings", test_config["bofa_savings"])
        atm = txns[2]
        assert atm.description == "ATM WITHDRAWAL"
        assert atm.amount == Decimal("60.00")
        assert atm.type == TransactionType.DEBIT


class TestCsvParserEdgeCases:
    def test_empty_file(self, parser, tmp_path):
        empty = tmp_path / "empty.csv"
        empty.write_text("")
        config = {
            "csv": {
                "date_column": "Date",
                "description_column": "Desc",
                "amount_column": "Amount",
                "date_format": "%m/%d/%Y",
                "amount_sign_convention": "negative_is_debit",
            }
        }
        txns = parser.parse(empty, "test", config)
        assert txns == []

    def test_missing_columns(self, parser, tmp_path):
        bad_csv = tmp_path / "bad.csv"
        bad_csv.write_text("Col1,Col2\na,b\n")
        config = {
            "csv": {
                "date_column": "Date",
                "description_column": "Desc",
                "amount_column": "Amount",
                "date_format": "%m/%d/%Y",
                "amount_sign_convention": "negative_is_debit",
            }
        }
        txns = parser.parse(bad_csv, "test", config)
        assert txns == []

    def test_separate_columns(self, parser, tmp_path):
        csv_file = tmp_path / "separate.csv"
        csv_file.write_text(
            "Date,Description,Debit,Credit\n"
            "01/05/2025,GROCERY STORE,50.00,\n"
            "01/06/2025,PAYROLL,,3000.00\n"
        )
        config = {
            "csv": {
                "date_column": "Date",
                "description_column": "Description",
                "debit_column": "Debit",
                "credit_column": "Credit",
                "date_format": "%m/%d/%Y",
                "amount_sign_convention": "separate_columns",
            }
        }
        txns = parser.parse(csv_file, "test", config)
        assert len(txns) == 2
        assert txns[0].type == TransactionType.DEBIT
        assert txns[0].amount == Decimal("50.00")
        assert txns[1].type == TransactionType.CREDIT
        assert txns[1].amount == Decimal("3000.00")
