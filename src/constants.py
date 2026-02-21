"""Shared constants for the Budgeter parser."""

import re

# --- Config validation constants ---

REQUIRED_TOP_KEYS = {"bank_name", "file_type"}
VALID_FILE_TYPES = {"csv", "pdf"}
VALID_SIGN_CONVENTIONS = {
    "negative_is_debit",
    "positive_is_debit",
    "separate_columns",
}

REQUIRED_CSV_KEYS = {
    "date_column",
    "description_column",
    "date_format",
    "amount_sign_convention",
}
REQUIRED_CSV_SINGLE_AMOUNT = {"amount_column"}
REQUIRED_CSV_SEPARATE = {"debit_column", "credit_column"}

REQUIRED_PDF_KEYS = {"date_format", "amount_sign_convention"}

# --- PDF parser constants ---

# Default regex for simple PDFs: DATE DESCRIPTION AMOUNT
DEFAULT_TXN_PATTERN = re.compile(
    r"(\d{1,2}/\d{1,2}(?:/\d{2,4})?)"  # date
    r"\s+"
    r"(.+?)"  # description (non-greedy)
    r"\s+"
    r"(-?\$?[\d,]+\.\d{2})"  # amount
    r"\s*$",  # end of line
    re.MULTILINE,
)

# Candidate column names for table header detection
DATE_COLUMN_CANDIDATES = ["date"]
DESC_COLUMN_CANDIDATES = ["description", "desc", "details"]
AMOUNT_COLUMN_CANDIDATES = ["amount", "amt"]

# Supported file extensions for ingestion
SUPPORTED_EXTENSIONS = {".csv", ".pdf"}
