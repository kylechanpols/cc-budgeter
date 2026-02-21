import json
import logging
import re
from pathlib import Path

logger = logging.getLogger(__name__)

REQUIRED_TOP_KEYS = {"bank_name", "file_type"}
VALID_FILE_TYPES = {"csv", "pdf"}
VALID_SIGN_CONVENTIONS = {"negative_is_debit", "positive_is_debit", "separate_columns"}

REQUIRED_CSV_KEYS = {"date_column", "description_column", "date_format", "amount_sign_convention"}
REQUIRED_CSV_SINGLE_AMOUNT = {"amount_column"}
REQUIRED_CSV_SEPARATE = {"debit_column", "credit_column"}

REQUIRED_PDF_KEYS = {"date_format", "amount_sign_convention"}


def load_config(config_path: Path) -> dict:
    """Load and validate bank_configs.json. Returns the parsed config dict."""
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(config_path, encoding="utf-8-sig") as f:
        config = json.load(f)

    if not isinstance(config, dict):
        raise ValueError("Config must be a JSON object with account names as keys")

    for account_name, account_config in config.items():
        _validate_account(account_name, account_config)

    return config


def _validate_account(account_name: str, cfg: dict) -> None:
    """Validate a single account config entry."""
    # Check top-level required keys
    for key in REQUIRED_TOP_KEYS:
        if key not in cfg:
            raise ValueError(f"Account '{account_name}' missing required key: '{key}'")

    file_type = cfg["file_type"]
    if file_type not in VALID_FILE_TYPES:
        raise ValueError(
            f"Account '{account_name}' has invalid file_type '{file_type}'. "
            f"Must be one of: {VALID_FILE_TYPES}"
        )

    if file_type == "csv":
        _validate_csv_config(account_name, cfg)
    elif file_type == "pdf":
        _validate_pdf_config(account_name, cfg)


def _validate_csv_config(account_name: str, cfg: dict) -> None:
    """Validate CSV-specific config fields."""
    csv_cfg = cfg.get("csv")
    if not csv_cfg:
        raise ValueError(f"Account '{account_name}' with file_type 'csv' must have a 'csv' block")

    for key in REQUIRED_CSV_KEYS:
        if key not in csv_cfg:
            raise ValueError(f"Account '{account_name}' csv config missing: '{key}'")

    convention = csv_cfg["amount_sign_convention"]
    if convention not in VALID_SIGN_CONVENTIONS:
        raise ValueError(
            f"Account '{account_name}' has invalid amount_sign_convention '{convention}'. "
            f"Must be one of: {VALID_SIGN_CONVENTIONS}"
        )

    if convention == "separate_columns":
        for key in REQUIRED_CSV_SEPARATE:
            if key not in csv_cfg:
                raise ValueError(
                    f"Account '{account_name}' with separate_columns convention "
                    f"missing: '{key}'"
                )
    else:
        for key in REQUIRED_CSV_SINGLE_AMOUNT:
            if key not in csv_cfg:
                raise ValueError(
                    f"Account '{account_name}' csv config missing: '{key}'"
                )


def _validate_pdf_config(account_name: str, cfg: dict) -> None:
    """Validate PDF-specific config fields."""
    pdf_cfg = cfg.get("pdf")
    if not pdf_cfg:
        raise ValueError(f"Account '{account_name}' with file_type 'pdf' must have a 'pdf' block")

    for key in REQUIRED_PDF_KEYS:
        if key not in pdf_cfg:
            raise ValueError(f"Account '{account_name}' pdf config missing: '{key}'")

    convention = pdf_cfg["amount_sign_convention"]
    if convention not in VALID_SIGN_CONVENTIONS:
        raise ValueError(
            f"Account '{account_name}' has invalid amount_sign_convention '{convention}'. "
            f"Must be one of: {VALID_SIGN_CONVENTIONS}"
        )

    # Validate optional transaction_pattern if present
    txn_pattern = pdf_cfg.get("transaction_pattern")
    if txn_pattern is not None:
        try:
            compiled = re.compile(txn_pattern)
        except re.error as e:
            raise ValueError(
                f"Account '{account_name}' has invalid transaction_pattern: {e}"
            )
        required_groups = {"date", "description", "amount"}
        actual_groups = set(compiled.groupindex.keys())
        missing = required_groups - actual_groups
        if missing:
            raise ValueError(
                f"Account '{account_name}' transaction_pattern missing named groups: {missing}. "
                f"Pattern must contain (?P<date>...), (?P<description>...), (?P<amount>...)"
            )

    # Validate optional statement_period_pattern if present
    period_pattern = pdf_cfg.get("statement_period_pattern")
    if period_pattern is not None:
        try:
            re.compile(period_pattern)
        except re.error as e:
            raise ValueError(
                f"Account '{account_name}' has invalid statement_period_pattern: {e}"
            )
