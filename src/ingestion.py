import logging
from pathlib import Path

from rich.console import Console

from src.models import Transaction
from src.parsers import get_parser

logger = logging.getLogger(__name__)
console = Console()

SUPPORTED_EXTENSIONS = {".csv", ".pdf"}


def ingest_all(input_dir: Path, config: dict) -> list[Transaction]:
    """Walk the input directory, dispatch files to parsers, and return all transactions."""
    if not input_dir.exists():
        raise FileNotFoundError(f"Input directory not found: {input_dir}")

    all_transactions: list[Transaction] = []
    files_processed = 0
    files_skipped = 0

    for subdir in sorted(input_dir.iterdir()):
        if not subdir.is_dir():
            continue

        account_name = subdir.name

        if account_name not in config:
            console.print(
                f"  [yellow]Warning: No config for account '{account_name}', skipping.[/yellow]"
            )
            files_skipped += 1
            continue

        account_config = config[account_name]

        for file_path in sorted(subdir.iterdir()):
            if not file_path.is_file():
                continue

            ext = file_path.suffix.lower()
            if ext not in SUPPORTED_EXTENSIONS:
                logger.debug("Skipping unsupported file: %s", file_path)
                continue

            file_type = ext.lstrip(".")

            try:
                parser = get_parser(file_type)
                txns = parser.parse(file_path, account_name, account_config)
                all_transactions.extend(txns)
                files_processed += 1
                console.print(
                    f"  Parsed [bold]{file_path.name}[/bold] "
                    f"({account_name}): {len(txns)} transactions"
                )
            except Exception as e:
                console.print(
                    f"  [red]Error parsing {file_path.name}: {e}[/red]"
                )
                files_skipped += 1

    console.print(
        f"\n  Files processed: {files_processed}, "
        f"skipped: {files_skipped}, "
        f"total transactions: {len(all_transactions)}"
    )

    return all_transactions
