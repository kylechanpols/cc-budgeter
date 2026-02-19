from abc import ABC, abstractmethod
from pathlib import Path

from src.models import Transaction


class BaseParser(ABC):
    @abstractmethod
    def parse(self, file_path: Path, account_name: str, config: dict) -> list[Transaction]:
        """Parse a single financial statement file and return normalized transactions."""
        ...
