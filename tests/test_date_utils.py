from datetime import date

import pytest

from src.utils.date_utils import extract_statement_end_date, infer_year_for_date


class TestInferYearForDate:
    def test_same_year(self):
        """Jan transaction with Feb statement end → same year."""
        assert infer_year_for_date(1, 15, date(2026, 2, 13)) == 2026

    def test_same_month(self):
        """Feb transaction with Feb statement end → same year."""
        assert infer_year_for_date(2, 1, date(2026, 2, 13)) == 2026

    def test_december_boundary(self):
        """Dec transaction with Jan statement end → prior year."""
        assert infer_year_for_date(12, 20, date(2026, 1, 15)) == 2025

    def test_november_with_january_end(self):
        """Nov transaction with Jan statement end → prior year."""
        assert infer_year_for_date(11, 30, date(2026, 1, 15)) == 2025

    def test_january_with_january_end(self):
        """Jan transaction with Jan statement end → same year."""
        assert infer_year_for_date(1, 5, date(2026, 1, 15)) == 2026


class TestExtractStatementEndDate:
    def test_extracts_end_date(self):
        pages = ["Statement Period: 01/16/2026 - 02/13/2026\nOther text"]
        pattern = r"(\d{2}/\d{2}/\d{4})\s*-\s*(\d{2}/\d{2}/\d{4})"
        result = extract_statement_end_date(pages, pattern)
        assert result == date(2026, 2, 13)

    def test_finds_on_later_page(self):
        pages = [
            "Page 1: no period here",
            "Page 2: Statement Period: 01/16/2026 - 02/13/2026",
        ]
        pattern = r"(\d{2}/\d{2}/\d{4})\s*-\s*(\d{2}/\d{2}/\d{4})"
        result = extract_statement_end_date(pages, pattern)
        assert result == date(2026, 2, 13)

    def test_raises_when_not_found(self):
        pages = ["No period here", "Still nothing"]
        pattern = r"(\d{2}/\d{2}/\d{4})\s*-\s*(\d{2}/\d{2}/\d{4})"
        with pytest.raises(ValueError, match="Statement period not found"):
            extract_statement_end_date(pages, pattern)

    def test_empty_pages(self):
        with pytest.raises(ValueError):
            extract_statement_end_date([], r"(\d+)-(\d+)")
