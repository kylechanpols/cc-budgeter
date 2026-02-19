from src.parsers.base import BaseParser
from src.parsers.csv_parser import CsvParser
from src.parsers.pdf_parser import PdfParser

_PARSERS: dict[str, BaseParser] = {
    "csv": CsvParser(),
    "pdf": PdfParser(),
}


def get_parser(file_type: str) -> BaseParser:
    """Get the parser for a given file type."""
    parser = _PARSERS.get(file_type)
    if not parser:
        raise ValueError(f"No parser registered for file type: '{file_type}'")
    return parser
