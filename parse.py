"""Budgeter CLI - Parse financial statements into a unified CSV."""
import sys
from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer(help="Parse bank and credit card statements into a unified CSV.")
console = Console()


@app.command()
def main(
    input: Path = typer.Option(
        "./statements", "--input", "-i",
        help="Input folder containing account subfolders with statements",
    ),
    output: Path = typer.Option(
        "./output/transactions.csv", "--output", "-o",
        help="Output CSV file path",
    ),
    config: Path = typer.Option(
        "./bank_configs.json", "--config", "-c",
        help="Bank configuration JSON file",
    ),
) -> None:
    """Parse bank and credit card statements into a unified CSV."""
    from src.config import load_config
    from src.dedup.detector import detect_duplicates
    from src.ingestion import ingest_all
    from src.output.csv_writer import write_errors, write_transactions

    try:
        # 1. Load config
        console.print(f"\n[bold]Loading config from {config}[/bold]")
        bank_config = load_config(config)
        console.print(f"  Found {len(bank_config)} account profile(s)")

        # 2. Ingest all files
        console.print(f"\n[bold]Scanning {input} for statements...[/bold]")
        transactions, parse_errors = ingest_all(input, bank_config)

        if not transactions:
            console.print("\n[yellow]No transactions found. Check your input folder and config.[/yellow]")
            raise typer.Exit(code=1)

        # 3. Detect duplicates
        transactions = detect_duplicates(transactions)
        dup_count = sum(1 for t in transactions if t.is_duplicate)

        # 4. Write output
        write_transactions(transactions, output)

        # 5. Write parse errors (if any)
        if parse_errors:
            errors_path = output.with_suffix(".errors.csv")
            write_errors(parse_errors, errors_path)

        # 6. Summary
        console.print("\n[bold green]Done![/bold green]")
        console.print(f"  Transactions: {len(transactions)}")
        if dup_count:
            console.print(f"  Duplicates flagged: [yellow]{dup_count}[/yellow]")
        if parse_errors:
            errors_path = output.with_suffix(".errors.csv")
            console.print(
                f"  Parse errors: [yellow]{len(parse_errors)}[/yellow]"
                f" (see {errors_path})"
            )
        console.print(f"  Output: {output}\n")

    except FileNotFoundError as e:
        console.print(f"\n[red]Error: {e}[/red]")
        raise typer.Exit(code=1)
    except ValueError as e:
        console.print(f"\n[red]Configuration error: {e}[/red]")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
