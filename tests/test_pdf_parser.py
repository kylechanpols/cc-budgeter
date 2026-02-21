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


SYNCHRONY_PDF = FIXTURES_DIR / "synchrony_cc" / "synchrony_feb2026.pdf"

SYNCHRONY_CONFIG = {
    "pdf": {
        "date_format": "%m/%d/%Y",
        "amount_sign_convention": "positive_is_debit",
        "prefer_text_extraction": True,
        "transaction_pattern": (
            r"^(?P<date>\d{2}/\d{2})\s+\S+\s+"
            r"(?P<description>.+?)\s+(?P<amount>-?\$[\d,]+\.\d{2})\s*$"
        ),
        "statement_period_pattern": r"(\d{2}/\d{2}/\d{4})\s*-\s*(\d{2}/\d{2}/\d{4})",
    }
}


class TestPdfParserSynchrony:
    def test_transaction_count(self, parser):
        """Should parse 7 transactions: 1 payment + 1 credit + 4 purchases + 1 interest.
        Excludes section headers, subtotals, and summary lines."""
        txns = parser.parse(SYNCHRONY_PDF, "synchrony_cc", SYNCHRONY_CONFIG)
        assert len(txns) == 7

    def test_purchase_is_debit(self, parser):
        txns = parser.parse(SYNCHRONY_PDF, "synchrony_cc", SYNCHRONY_CONFIG)
        # Find the Walmart purchase
        walmart = [t for t in txns if "WAL-MART" in t.description][0]
        assert walmart.amount == Decimal("5.44")
        assert walmart.type == TransactionType.DEBIT

    def test_payment_is_credit(self, parser):
        txns = parser.parse(SYNCHRONY_PDF, "synchrony_cc", SYNCHRONY_CONFIG)
        payment = [t for t in txns if "PAYMENT" in t.description][0]
        assert payment.amount == Decimal("600.00")
        assert payment.type == TransactionType.CREDIT

    def test_refund_is_credit(self, parser):
        txns = parser.parse(SYNCHRONY_PDF, "synchrony_cc", SYNCHRONY_CONFIG)
        refund = [t for t in txns if "RETURN CREDIT" in t.description][0]
        assert refund.amount == Decimal("16.41")
        assert refund.type == TransactionType.CREDIT

    def test_year_inferred_from_statement_period(self, parser):
        """All dates should have year 2026 inferred from the statement period."""
        txns = parser.parse(SYNCHRONY_PDF, "synchrony_cc", SYNCHRONY_CONFIG)
        for txn in txns:
            assert txn.date.year == 2026, (
                f"Expected year 2026, got {txn.date} for '{txn.description}'"
            )

    def test_dates_correct(self, parser):
        txns = parser.parse(SYNCHRONY_PDF, "synchrony_cc", SYNCHRONY_CONFIG)
        walmart = [t for t in txns if "WAL-MART" in t.description][0]
        assert walmart.date == date(2026, 1, 16)
        amazon = [t for t in txns if "AMAZON" in t.description][0]
        assert amazon.date == date(2026, 2, 1)

    def test_section_headers_not_parsed(self, parser):
        """Lines like 'Payments -$600.00' and 'Total -$600.00' should not be transactions."""
        txns = parser.parse(SYNCHRONY_PDF, "synchrony_cc", SYNCHRONY_CONFIG)
        descriptions = [t.description for t in txns]
        for desc in descriptions:
            assert not desc.startswith("Total"), f"Subtotal parsed as transaction: {desc}"
            assert desc != "Payments", "Section header parsed as transaction"

    def test_source_file(self, parser):
        txns = parser.parse(SYNCHRONY_PDF, "synchrony_cc", SYNCHRONY_CONFIG)
        assert txns[0].source_file == "synchrony_feb2026.pdf"
        assert txns[0].account_name == "synchrony_cc"

    def test_description_excludes_reference_id(self, parser):
        """Reference IDs like '8755719D900XS6H14' should NOT be in the description."""
        txns = parser.parse(SYNCHRONY_PDF, "synchrony_cc", SYNCHRONY_CONFIG)
        for txn in txns:
            # Reference IDs are 16+ char alphanumeric strings
            words = txn.description.split()
            for word in words:
                if len(word) >= 16 and word.isalnum():
                    pytest.fail(f"Reference ID '{word}' found in description: {txn.description}")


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
