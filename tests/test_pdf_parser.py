from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from src.models import TransactionType
from src.parsers.pdf_parser import PdfParser

FIXTURES_DIR = Path(__file__).parent / "fixtures"
AMEX_PDF = FIXTURES_DIR / "amex_cc" / "amex_jan2025.pdf"

AMEX_CONFIG = {
    "pdf": {
        "date_format": "%m/%d/%y",
        "amount_sign_convention": "positive_is_debit",
    }
}


@pytest.fixture
def parser():
    return PdfParser()


class TestPdfParserAmex:
    def test_parse_transaction_count(self, parser):
        txns = parser.parse(AMEX_PDF, "amex_cc", AMEX_CONFIG)
        assert len(txns) == 6

    def test_parse_expense(self, parser):
        txns = parser.parse(AMEX_PDF, "amex_cc", AMEX_CONFIG)
        whole_foods = txns[0]
        assert whole_foods.date == date(2025, 1, 3)
        assert whole_foods.description == "WHOLE FOODS MARKET"
        assert whole_foods.amount == Decimal("87.32")
        assert whole_foods.type == TransactionType.DEBIT

    def test_parse_payment_is_credit(self, parser):
        txns = parser.parse(AMEX_PDF, "amex_cc", AMEX_CONFIG)
        payment = txns[4]
        assert payment.description == "PAYMENT RECEIVED - THANK YOU"
        assert payment.amount == Decimal("500.00")
        assert payment.type == TransactionType.CREDIT

    def test_source_file(self, parser):
        txns = parser.parse(AMEX_PDF, "amex_cc", AMEX_CONFIG)
        assert txns[0].source_file == "amex_jan2025.pdf"
        assert txns[0].account_name == "amex_cc"


class TestPdfParserEdgeCases:
    def test_nonexistent_file(self, parser):
        txns = parser.parse(Path("nonexistent.pdf"), "test", AMEX_CONFIG)
        assert txns == []

    def test_empty_pdf(self, parser, tmp_path):
        # Create a minimal empty-ish PDF
        from fpdf import FPDF

        pdf = FPDF()
        pdf.add_page()
        pdf.output(str(tmp_path / "empty.pdf"))
        txns = parser.parse(tmp_path / "empty.pdf", "test", AMEX_CONFIG)
        assert txns == []
