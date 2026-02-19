import logging
import re
from pathlib import Path

import pdfplumber

from src.models import Transaction
from src.parsers.base import BaseParser
from src.utils.amount_utils import classify_transaction, parse_amount
from src.utils.date_utils import parse_date

logger = logging.getLogger(__name__)


class PdfParser(BaseParser):
    def parse(self, file_path: Path, account_name: str, config: dict) -> list[Transaction]:
        """Parse a PDF financial statement using pdfplumber."""
        pdf_cfg = config["pdf"]
        date_fmt = pdf_cfg["date_format"]
        sign_convention = pdf_cfg["amount_sign_convention"]

        try:
            with pdfplumber.open(file_path) as pdf:
                # Check if text-based
                first_page_text = pdf.pages[0].extract_text() if pdf.pages else ""
                if not first_page_text or len(first_page_text.strip()) < 20:
                    logger.warning(
                        "File %s appears to be scanned/image-based. "
                        "Text-based extraction is not possible. Skipping.",
                        file_path,
                    )
                    return []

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
                date_col_idx = self._find_column(headers, ["date"])
                desc_col_idx = self._find_column(headers, ["description", "desc", "details"])
                amount_col_idx = self._find_column(headers, ["amount", "amt"])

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
        """Fallback: extract transactions using regex on extracted text."""
        transactions: list[Transaction] = []
        # Pattern: date, description, amount (with optional sign/currency)
        # Matches lines like: "01/15/25  STARBUCKS COFFEE  $5.75"
        pattern = re.compile(
            r"(\d{1,2}/\d{1,2}(?:/\d{2,4})?)"  # date
            r"\s+"
            r"(.+?)"  # description (non-greedy)
            r"\s+"
            r"(-?\$?[\d,]+\.\d{2})"  # amount
            r"\s*$",  # end of line
            re.MULTILINE,
        )

        for page_num, page in enumerate(pdf.pages, start=1):
            text = page.extract_text()
            if not text:
                continue

            for match in pattern.finditer(text):
                raw_date, raw_desc, raw_amount = match.groups()
                try:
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

        return transactions
