import csv
import logging
from pathlib import Path

from rich.console import Console

from src.constants import SUPPORTED_EXTENSIONS
from src.models import ParseError, Transaction
from src.parsers import get_parser

logger = logging.getLogger(__name__)
console = Console()


def ingest_all(
    input_dir: Path, config: dict
) -> tuple[list[Transaction], list[ParseError]]:
    """Walk the input directory, dispatch files to parsers, return transactions and errors.

    Supports two layouts:
      1. Subfolder-based: statements/<account_name>/file.csv (account_name matches config key)
      2. Flat: statements/file.csv (auto-detects config by matching CSV headers)
    """
    if not input_dir.exists():
        raise FileNotFoundError(f"Input directory not found: {input_dir}")

    all_transactions: list[Transaction] = []
    all_errors: list[ParseError] = []
    files_processed = 0
    files_skipped = 0

    for entry in sorted(input_dir.iterdir()):
        if entry.is_dir():
            # Subfolder-based layout: folder name = account_name (or alias)
            folder_name = entry.name

            if folder_name in config:
                account_name = folder_name
                account_config = config[account_name]
            else:
                account_name, account_config = _resolve_account(
                    folder_name, config
                )
                if account_name is None:
                    console.print(
                        f"  [yellow]Warning: No config for folder "
                        f"'{folder_name}', skipping.[/yellow]"
                    )
                    files_skipped += 1
                    continue
                console.print(
                    f"  Matched folder [bold]{folder_name}[/bold] "
                    f"to [cyan]{account_name}[/cyan] via alias"
                )

            for file_path in sorted(entry.iterdir()):
                proc, skip = _process_file(
                    file_path, account_name, account_config,
                    all_transactions, all_errors,
                )
                files_processed += proc
                files_skipped += skip

        elif entry.is_file():
            # Flat layout: file directly in input root, auto-detect config
            ext = entry.suffix.lower()
            if ext not in SUPPORTED_EXTENSIONS:
                continue

            file_type = ext.lstrip(".")
            account_name, account_config = _detect_config(entry, file_type, config)

            if account_name is None:
                console.print(
                    f"  [yellow]Warning: Could not match '{entry.name}' to any "
                    f"bank config (no matching columns). Skipping.[/yellow]"
                )
                files_skipped += 1
                continue

            proc, skip = _process_file(
                entry, account_name, account_config,
                all_transactions, all_errors,
            )
            files_processed += proc
            files_skipped += skip

    console.print(
        f"\n  Files processed: {files_processed}, "
        f"skipped: {files_skipped}, "
        f"total transactions: {len(all_transactions)}"
    )

    return all_transactions, all_errors


def _process_file(
    file_path: Path,
    account_name: str,
    account_config: dict,
    all_transactions: list[Transaction],
    all_errors: list[ParseError],
) -> tuple[int, int]:
    """Parse a single file. Returns (files_processed, files_skipped)."""
    if not file_path.is_file():
        return 0, 0

    ext = file_path.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        logger.debug("Skipping unsupported file: %s", file_path)
        return 0, 0

    file_type = ext.lstrip(".")

    try:
        parser = get_parser(file_type)
        txns = parser.parse(file_path, account_name, account_config)
        all_transactions.extend(txns)
        # Collect any row-level parse errors from the parser
        if hasattr(parser, "errors") and parser.errors:
            all_errors.extend(parser.errors)
        console.print(
            f"  Parsed [bold]{file_path.name}[/bold] "
            f"({account_name}): {len(txns)} transactions"
        )
        return 1, 0
    except Exception as e:
        console.print(f"  [red]Error parsing {file_path.name}: {e}[/red]")
        all_errors.append(ParseError(
            source_file=file_path.name,
            account_name=account_name,
            error=str(e),
        ))
        return 0, 1


def _resolve_account(
    folder_name: str, config: dict
) -> tuple[str | None, dict | None]:
    """Resolve a folder name to an account config via folder_aliases."""
    for account_name, acfg in config.items():
        aliases = acfg.get("folder_aliases", [])
        if folder_name in aliases:
            return account_name, acfg
    return None, None


def _detect_config(
    file_path: Path, file_type: str, config: dict
) -> tuple[str | None, dict | None]:
    """Auto-detect the bank config for a root-level file by matching CSV headers."""
    if file_type == "csv":
        try:
            with open(file_path, encoding="utf-8-sig", newline="") as f:
                reader = csv.reader(f)
                headers = {h.strip() for h in next(reader)}
        except (StopIteration, OSError):
            return None, None

        # Score each CSV config by how many expected columns are present in the file
        best_match = None
        best_score = 0
        for account_name, acfg in config.items():
            if acfg.get("file_type") != "csv":
                continue
            csv_cfg = acfg.get("csv", {})
            expected = {
                csv_cfg.get("date_column"),
                csv_cfg.get("description_column"),
                csv_cfg.get("amount_column"),
                csv_cfg.get("debit_column"),
                csv_cfg.get("credit_column"),
            }
            expected.discard(None)
            score = len(expected & headers)
            if score > best_score:
                best_score = score
                best_match = (account_name, acfg)

        if best_match and best_score >= 2:
            console.print(
                f"  Auto-detected [bold]{file_path.name}[/bold] as "
                f"[cyan]{best_match[0]}[/cyan] (matched {best_score} columns)"
            )
            return best_match

    # For PDFs: try each matching config and pick the one that extracts
    # the most transactions (handles multiple PDF bank profiles).
    if file_type == "pdf":
        best_match = None
        best_count = -1
        for account_name, acfg in config.items():
            if acfg.get("file_type") != "pdf":
                continue
            try:
                parser = get_parser("pdf")
                txns = parser.parse(file_path, account_name, acfg)
                if len(txns) > best_count:
                    best_count = len(txns)
                    best_match = (account_name, acfg)
            except Exception:
                continue

        if best_match and best_count > 0:
            console.print(
                f"  Auto-detected [bold]{file_path.name}[/bold] as "
                f"[cyan]{best_match[0]}[/cyan] "
                f"({best_count} transactions extracted)"
            )
            return best_match

    # Fallback: first config with matching file_type
    for account_name, acfg in config.items():
        if acfg.get("file_type") == file_type:
            console.print(
                f"  Using [cyan]{account_name}[/cyan] config for "
                f"[bold]{file_path.name}[/bold] "
                f"(first matching {file_type} profile)"
            )
            return account_name, acfg

    return None, None
