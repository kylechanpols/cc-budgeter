import logging
import re
from datetime import date as date_type
from pathlib import Path

import pdfplumber

from src.constants import (
    AMOUNT_COLUMN_CANDIDATES,
    DATE_COLUMN_CANDIDATES,
    DEFAULT_TXN_PATTERN,
    DESC_COLUMN_CANDIDATES,
)
from src.models import ParseError, Transaction
from src.parsers.base import BaseParser
from src.utils.amount_utils import classify_transaction, parse_amount
from src.utils.date_utils import (
    extract_statement_end_date,
    infer_year_for_date,
    parse_date,
)

logger = logging.getLogger(__name__)


class PdfParser(BaseParser):
    def __init__(self) -> None:
        self.errors: list[ParseError] = []

    def parse(self, file_path: Path, account_name: str, config: dict) -> list[Transaction]:
        """Parse a PDF financial statement using pdfplumber."""
        self.errors = []
        pdf_cfg = config["pdf"]
        date_fmt = pdf_cfg["date_format"]
        sign_convention = pdf_cfg["amount_sign_convention"]

        try:
            with pdfplumber.open(file_path) as pdf:
                # Check if text-based
                first_page_text = pdf.pages[0].extract_text() if pdf.pages else ""
                if not first_page_text or len(first_page_text.strip()) < 20:
                    # TODO: Add OCR-based extraction (e.g. pytesseract) for
                    # scanned/image-based PDFs that have no extractable text.
                    logger.warning(
                        "File %s appears to be scanned/image-based. "
                        "Text-based extraction is not possible. Skipping.",
                        file_path,
                    )
                    return []

                prefer_text = pdf_cfg.get("prefer_text_extraction", False)

                if prefer_text:
                    transactions = self._extract_from_text(
                        pdf, file_path, account_name, pdf_cfg, date_fmt, sign_convention
                    )
                else:
                    # Try table extraction first, fall back to text extraction
                    transactions = self._extract_from_tables(
                        pdf, file_path, account_name, pdf_cfg, date_fmt, sign_convention
                    )
                    if not transactions:
                        transactions = self._extract_from_text(
                            pdf, file_path, account_name, pdf_cfg, date_fmt, sign_convention
                        )

        except Exception as e:
            logger.warning("Failed to parse PDF %s: %s", file_path, e)
            return []

        logger.info("Parsed %d transactions from %s", len(transactions), file_path)
        return transactions

    def _extract_from_tables(
        self,
        pdf: pdfplumber.PDF,
        file_path: Path,
        account_name: str,
        pdf_cfg: dict,
        date_fmt: str,
        sign_convention: str,
    ) -> list[Transaction]:
        """Extract transactions from PDF tables."""
        transactions: list[Transaction] = []

        for page_num, page in enumerate(pdf.pages, start=1):
            tables = page.extract_tables()
            if not tables:
                continue

            for table in tables:
                if not table or len(table) < 2:
                    continue

                # Find the header row (contains "Date" and "Amount" or similar)
                header_idx = self._find_header_row(table)
                if header_idx is None:
                    continue

                headers = [str(cell).strip() if cell else "" for cell in table[header_idx]]

                # Find column indices
                date_col_idx = self._find_column(headers, DATE_COLUMN_CANDIDATES)
                desc_col_idx = self._find_column(headers, DESC_COLUMN_CANDIDATES)
                amount_col_idx = self._find_column(headers, AMOUNT_COLUMN_CANDIDATES)

                if date_col_idx is None or amount_col_idx is None:
                    continue

                # Parse data rows
                for row_idx in range(header_idx + 1, len(table)):
                    row = table[row_idx]
                    txn = self._parse_table_row(
                        row, date_col_idx, desc_col_idx, amount_col_idx,
                        file_path, account_name, date_fmt, sign_convention,
                        page_num, row_idx,
                    )
                    if txn:
                        transactions.append(txn)

        return transactions

    def _find_header_row(self, table: list[list]) -> int | None:
        """Find the row index that looks like a header (contains 'date' and 'amount')."""
        for i, row in enumerate(table):
            row_text = " ".join(str(cell).lower() for cell in row if cell)
            if "date" in row_text and ("amount" in row_text or "amt" in row_text):
                return i
        return None

    def _find_column(self, headers: list[str], candidates: list[str]) -> int | None:
        """Find a column index by matching against candidate names (case-insensitive)."""
        for i, header in enumerate(headers):
            for candidate in candidates:
                if candidate in header.lower():
                    return i
        return None

    def _parse_table_row(
        self,
        row: list,
        date_col_idx: int,
        desc_col_idx: int | None,
        amount_col_idx: int,
        file_path: Path,
        account_name: str,
        date_fmt: str,
        sign_convention: str,
        page_num: int,
        row_idx: int,
    ) -> Transaction | None:
        """Parse a single table row into a Transaction."""
        try:
            raw_date = str(row[date_col_idx]).strip() if row[date_col_idx] else ""
            raw_amount = str(row[amount_col_idx]).strip() if row[amount_col_idx] else ""

            if not raw_date or not raw_amount:
                return None

            # Skip rows where date doesn't look like a date
            if not re.match(r"\d", raw_date):
                return None

            txn_date = parse_date(raw_date, date_fmt)
            signed_amount = parse_amount(raw_amount)
            amount, txn_type = classify_transaction(signed_amount, sign_convention)

            description = ""
            if desc_col_idx is not None and row[desc_col_idx]:
                description = str(row[desc_col_idx]).strip()
            description = " ".join(description.split())

            return Transaction(
                date=txn_date,
                description=description,
                amount=amount,
                type=txn_type,
                account_name=account_name,
                source_file=file_path.name,
            )
        except (ValueError, IndexError) as e:
            logger.debug(
                "Page %d, row %d in %s: %s", page_num, row_idx, file_path, e
            )
            self.errors.append(ParseError(
                source_file=file_path.name,
                account_name=account_name,
                error=str(e),
                page=page_num,
                row=row_idx,
            ))
            return None

    def _extract_from_text(
        self,
        pdf: pdfplumber.PDF,
        file_path: Path,
        account_name: str,
        pdf_cfg: dict,
        date_fmt: str,
        sign_convention: str,
    ) -> list[Transaction]:
        """Extract transactions using regex on extracted text.

        Supports two modes:
        - Custom pattern: uses named groups (?P<date>), (?P<description>), (?P<amount>)
          from config's `transaction_pattern`
        - Default pattern: uses positional groups for simple DATE DESCRIPTION AMOUNT lines
        """
        transactions: list[Transaction] = []

        # Determine which regex to use
        custom_pattern_str = pdf_cfg.get("transaction_pattern")
        if custom_pattern_str:
            pattern = re.compile(custom_pattern_str, re.MULTILINE)
            use_named_groups = True
        else:
            pattern = DEFAULT_TXN_PATTERN
            use_named_groups = False

        # Extract statement end date for year inference (if configured)
        statement_end = self._get_statement_end_date(pdf, pdf_cfg)

        for page_num, page in enumerate(pdf.pages, start=1):
            text = page.extract_text()
            if not text:
                continue

            for match in pattern.finditer(text):
                try:
                    if use_named_groups:
                        raw_date = match.group("date")
                        raw_desc = match.group("description")
                        raw_amount = match.group("amount")
                    else:
                        raw_date, raw_desc, raw_amount = match.groups()

                    # Infer year if date has no year component
                    raw_date = self._infer_year(raw_date, statement_end)

                    txn_date = parse_date(raw_date, date_fmt)
                    signed_amount = parse_amount(raw_amount)
                    amount, txn_type = classify_transaction(signed_amount, sign_convention)
                    description = " ".join(raw_desc.strip().split())

                    transactions.append(Transaction(
                        date=txn_date,
                        description=description,
                        amount=amount,
                        type=txn_type,
                        account_name=account_name,
                        source_file=file_path.name,
                    ))
                except (ValueError, KeyError) as e:
                    logger.debug("Page %d text match in %s: %s", page_num, file_path, e)
                    self.errors.append(ParseError(
                        source_file=file_path.name,
                        account_name=account_name,
                        error=str(e),
                        page=page_num,
                    ))

        return transactions

    def _get_statement_end_date(
        self, pdf: pdfplumber.PDF, pdf_cfg: dict
    ) -> date_type | None:
        """Extract the statement end date from the PDF if a period pattern is configured."""
        period_pattern = pdf_cfg.get("statement_period_pattern")
        if not period_pattern:
            return None

        pages_text = []
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                pages_text.append(text)

        try:
            return extract_statement_end_date(pages_text, period_pattern)
        except ValueError as e:
            logger.warning("Could not extract statement period: %s", e)
            return None

    @staticmethod
    def _infer_year(raw_date: str, statement_end: date_type | None) -> str:
        """If the date is MM/DD only and we have a statement end date, add the year."""
        if statement_end is None:
            return raw_date

        # Check if date already has a year (contains two slashes like MM/DD/YYYY)
        parts = raw_date.strip().split("/")
        if len(parts) >= 3:
            return raw_date

        # MM/DD only — infer year
        try:
            month, day = int(parts[0]), int(parts[1])
            year = infer_year_for_date(month, day, statement_end)
            return f"{raw_date}/{year}"
        except (ValueError, IndexError):
            return raw_date
