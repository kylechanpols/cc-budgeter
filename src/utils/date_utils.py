import re
from datetime import date, datetime


def parse_date(raw: str, fmt: str) -> date:
    """Parse a date string with the given strftime format. Returns a date object."""
    raw = raw.strip()
    return datetime.strptime(raw, fmt).date()


def extract_statement_end_date(
    pages_text: list[str], period_pattern: str, date_fmt: str = "%m/%d/%Y"
) -> date:
    """Extract the statement end date by scanning all pages for a period pattern.

    Args:
        pages_text: List of extracted text strings, one per page.
        period_pattern: Regex with two groups: (start_date, end_date).
        date_fmt: strftime format for the dates in the period string.

    Returns:
        The end date parsed from the statement period.

    Raises:
        ValueError: If the pattern is not found in any page.
    """
    compiled = re.compile(period_pattern)
    for page_text in pages_text:
        match = compiled.search(page_text)
        if match:
            end_date_str = match.group(2).strip()
            return datetime.strptime(end_date_str, date_fmt).date()

    raise ValueError(
        f"Statement period not found in any page using pattern: {period_pattern}"
    )


def infer_year_for_date(month: int, day: int, statement_end: date) -> int:
    """Infer the correct year for a MM/DD date given the statement end date.

    Handles the Dec→Jan boundary: if the transaction month is greater than
    the statement end month, the transaction is from the prior year.
    """
    if month > statement_end.month:
        return statement_end.year - 1
    return statement_end.year
