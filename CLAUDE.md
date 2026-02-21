# Budgeter - Project Guide

## Overview
Personal finance app that parses bank/credit card statements (CSV and PDF) from local folders and outputs a combined CSV of all transactions. Currently a Python-based POC.

## Tech Stack
- **Python 3.12+** with editable install (`pip install -e ".[dev]"`)
- **pdfplumber** for PDF text/table extraction
- **Typer + Rich** for CLI
- **decimal.Decimal** for all financial amounts (never floats)
- **pytest** for testing, **ruff** for linting

## Project Structure
```
parse.py                  # CLI entry point (Typer)
bank_configs.json         # Production bank profiles
src/
  models.py               # Transaction dataclass, TransactionType enum
  config.py               # Config loader + validation
  ingestion.py            # Folder walker, auto-detection for flat layouts
  parsers/
    base.py               # BaseParser ABC
    csv_parser.py          # Config-driven CSV parser (csv.DictReader)
    pdf_parser.py          # PDF parser (pdfplumber tables + text regex fallback)
    __init__.py            # Parser registry: {"csv": CsvParser, "pdf": PdfParser}
  output/
    csv_writer.py          # Output CSV with signed_amount column
  dedup/
    detector.py            # Fingerprint-based duplicate detection
  utils/
    date_utils.py          # parse_date, extract_statement_end_date, infer_year_for_date
    amount_utils.py        # parse_amount (handles $, commas, parens), classify_transaction
tests/
  fixtures/                # Synthetic test data (CSVs + generated PDFs)
    bank_configs.json      # Test fixture config (mirrors production)
    generate_test_pdf.py   # Generates Amex test PDF
    generate_synchrony_pdf.py  # Generates Synchrony test PDF
```

## Key Architecture Decisions
- **Config-driven parsing**: Each bank gets a JSON profile in `bank_configs.json` with file_type, column mappings (CSV), date formats, amount sign conventions, and optional custom regex (PDF)
- **Sign conventions**: `negative_is_debit`, `positive_is_debit`, `separate_columns`
- **PDF custom regex**: Banks like Synchrony use `transaction_pattern` (named groups: date, description, amount) and `statement_period_pattern` for year inference from MM/DD-only dates
- **`prefer_text_extraction`**: Skips table extraction for PDFs where tables produce false positives
- **Folder layouts**: Subfolder-based (`statements/<account_name>/file.ext`) or flat (auto-detects CSV config by header scoring; PDFs fall back to first matching profile)

## Running
```bash
# Install
pip install -e ".[dev]"

# Parse statements
python parse.py --input ./statements --output ./output/transactions.csv --config ./bank_configs.json

# Tests (68 total)
pytest tests/ -v

# Lint
ruff check src/ tests/
```

## Supported Banks
| Account Key | Bank | Format | Notes |
|---|---|---|---|
| chase_checking | Chase | CSV | negative_is_debit |
| bofa_savings | Bank of America | CSV | negative_is_debit |
| amex_cc | American Express | PDF | Table extraction, positive_is_debit |
| synchrony_cc | Synchrony Bank | PDF | Text extraction with custom regex, year inference from statement period |

## Current Status (as of Feb 2026)
- CSV parsing: complete and validated against real Chase data
- PDF parsing: complete for Amex (synthetic) and Synchrony (validated against real statement)
- Duplicate detection: fingerprint-based (date + amount + description + account_name)
- Output: sorted by date, with signed_amount column
- All 68 tests passing, 0 lint errors

## Known Limitations / Future Work
- PDF flat-layout auto-detection picks first matching PDF profile (no header scoring like CSV)
- Interest charge descriptions lose first word to regex ref ID token (e.g., "CHARGE ON PURCHASES" instead of "INTEREST CHARGE ON PURCHASES") — cosmetic only
- No categorization engine yet (category column exists but is always empty)
- PRD mentions additional features: budgeting, goal tracking, insights — not yet started
