from datetime import date, datetime


def parse_date(raw: str, fmt: str) -> date:
    """Parse a date string with the given strftime format. Returns a date object."""
    raw = raw.strip()
    return datetime.strptime(raw, fmt).date()
