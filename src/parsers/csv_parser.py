import csv
import logging
from decimal import Decimal
from pathlib import Path

from src.models import Transaction, TransactionType
from src.parsers.base import BaseParser
from src.utils.amount_utils import classify_transaction, parse_amount
from src.utils.date_utils import parse_date

logger = logging.getLogger(__name__)


class CsvParser(BaseParser):
    def parse(self, file_path: Path, account_name: str, config: dict) -> list[Transaction]:
        """Parse a CSV bank/credit card statement using the account's config."""
        csv_cfg = config["csv"]
        delimiter = csv_cfg.get("delimiter", ",")
        skip_rows = csv_cfg.get("skip_header_rows", 0)
        date_col = csv_cfg["date_column"]
        desc_col = csv_cfg["description_column"]
        date_fmt = csv_cfg["date_format"]
        sign_convention = csv_cfg["amount_sign_convention"]

        transactions: list[Transaction] = []

        try:
            with open(file_path, encoding="utf-8-sig", newline="") as f:
                # Skip header rows if configured
                for _ in range(skip_rows):
                    next(f)

                reader = csv.DictReader(f, delimiter=delimiter)

                if reader.fieldnames is None:
                    logger.warning("File %s has no headers, skipping", file_path)
                    return []

                # Validate required columns exist
                headers = set(reader.fieldnames)
                required = {date_col, desc_col}
                if sign_convention == "separate_columns":
                    required.add(csv_cfg["debit_column"])
                    required.add(csv_cfg["credit_column"])
                else:
                    required.add(csv_cfg["amount_column"])

                missing = required - headers
                if missing:
                    logger.warning(
                        "File %s missing expected columns: %s (has: %s). Skipping.",
                        file_path, missing, headers,
                    )
                    return []

                for row_num, row in enumerate(reader, start=2 + skip_rows):
                    txn = self._parse_row(
                        row, row_num, file_path, account_name,
                        csv_cfg, date_col, desc_col, date_fmt, sign_convention,
                    )
                    if txn:
                        transactions.append(txn)

        except Exception as e:
            logger.warning("Failed to parse %s: %s", file_path, e)
            return []

        logger.info("Parsed %d transactions from %s", len(transactions), file_path)
        return transactions

    def _parse_row(
        self,
        row: dict,
        row_num: int,
        file_path: Path,
        account_name: str,
        csv_cfg: dict,
        date_col: str,
        desc_col: str,
        date_fmt: str,
        sign_convention: str,
    ) -> Transaction | None:
        """Parse a single CSV row into a Transaction, or None if unparseable."""
        try:
            raw_date = row.get(date_col, "").strip()
            raw_desc = row.get(desc_col, "").strip()

            if not raw_date or not raw_desc:
                return None

            txn_date = parse_date(raw_date, date_fmt)
            description = " ".join(raw_desc.split())  # Collapse whitespace

            if sign_convention == "separate_columns":
                amount, txn_type = self._parse_separate_columns(row, csv_cfg)
            else:
                raw_amount = row.get(csv_cfg["amount_column"], "").strip()
                if not raw_amount:
                    return None
                signed_amount = parse_amount(raw_amount)
                amount, txn_type = classify_transaction(signed_amount, sign_convention)

            source_file = file_path.name

            return Transaction(
                date=txn_date,
                description=description,
                amount=amount,
                type=txn_type,
                account_name=account_name,
                source_file=source_file,
            )

        except (ValueError, KeyError) as e:
            logger.warning("Row %d in %s: %s", row_num, file_path, e)
            return None

    def _parse_separate_columns(
        self, row: dict, csv_cfg: dict
    ) -> tuple[Decimal, TransactionType]:
        """Handle banks with separate debit/credit columns."""
        debit_col = csv_cfg["debit_column"]
        credit_col = csv_cfg["credit_column"]

        raw_debit = row.get(debit_col, "").strip()
        raw_credit = row.get(credit_col, "").strip()

        if raw_debit:
            return parse_amount(raw_debit), TransactionType.DEBIT
        elif raw_credit:
            return parse_amount(raw_credit), TransactionType.CREDIT
        else:
            raise ValueError(f"Both '{debit_col}' and '{credit_col}' are empty")
