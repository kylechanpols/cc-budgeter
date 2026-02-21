"""End-to-end integration tests for the full Budgeter pipeline."""
import csv
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

from src.config import load_config
from src.dedup.detector import detect_duplicates
from src.ingestion import ingest_all
from src.output.csv_writer import write_transactions

FIXTURES_DIR = Path(__file__).parent / "fixtures"


class TestE2EPipeline:
    """Test the full pipeline programmatically."""

    def test_full_pipeline_transaction_count(self):
        config = load_config(FIXTURES_DIR / "bank_configs.json")
        txns, _errors = ingest_all(FIXTURES_DIR, config)
        assert len(txns) == 24

    def test_full_pipeline_accounts(self):
        config = load_config(FIXTURES_DIR / "bank_configs.json")
        txns, _errors = ingest_all(FIXTURES_DIR, config)
        accounts = {t.account_name for t in txns}
        assert accounts == {"chase_checking", "bofa_savings", "amex_cc", "synchrony_cc"}

    def test_full_pipeline_dedup(self):
        config = load_config(FIXTURES_DIR / "bank_configs.json")
        txns, _errors = ingest_all(FIXTURES_DIR, config)
        txns = detect_duplicates(txns)
        dups = [t for t in txns if t.is_duplicate]
        assert len(dups) == 1
        assert dups[0].description == "STARBUCKS"

    def test_full_pipeline_output_csv(self, tmp_path):
        config = load_config(FIXTURES_DIR / "bank_configs.json")
        txns, _errors = ingest_all(FIXTURES_DIR, config)
        txns = detect_duplicates(txns)

        output_path = tmp_path / "transactions.csv"
        write_transactions(txns, output_path)

        with open(output_path) as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) == 24

        # Verify schema columns
        expected_cols = [
            "date", "description", "amount", "signed_amount", "type",
            "account_name", "source_file", "category", "duplicate",
        ]
        assert list(rows[0].keys()) == expected_cols

        # Verify no nulls in required fields
        for row in rows:
            assert row["date"], f"Empty date in row: {row}"
            assert row["description"], f"Empty description in row: {row}"
            assert row["amount"], f"Empty amount in row: {row}"
            assert row["type"] in ("debit", "credit"), f"Bad type in row: {row}"
            assert row["account_name"], f"Empty account in row: {row}"
            assert row["source_file"], f"Empty source_file in row: {row}"

    def test_full_pipeline_date_normalization(self, tmp_path):
        """All dates should be YYYY-MM-DD regardless of source format."""
        config = load_config(FIXTURES_DIR / "bank_configs.json")
        txns, _errors = ingest_all(FIXTURES_DIR, config)

        output_path = tmp_path / "transactions.csv"
        write_transactions(txns, output_path)

        with open(output_path) as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Verify YYYY-MM-DD format
                parts = row["date"].split("-")
                assert len(parts) == 3
                assert len(parts[0]) == 4  # year
                assert len(parts[1]) == 2  # month
                assert len(parts[2]) == 2  # day

    def test_full_pipeline_amounts_positive(self, tmp_path):
        """All amounts in output should be positive."""
        config = load_config(FIXTURES_DIR / "bank_configs.json")
        txns, _errors = ingest_all(FIXTURES_DIR, config)

        output_path = tmp_path / "transactions.csv"
        write_transactions(txns, output_path)

        with open(output_path) as f:
            reader = csv.DictReader(f)
            for row in reader:
                amount = Decimal(row["amount"])
                assert amount >= 0, f"Negative amount in row: {row}"

    def test_full_pipeline_sorted_by_date(self, tmp_path):
        """Output should be sorted by date."""
        config = load_config(FIXTURES_DIR / "bank_configs.json")
        txns, _errors = ingest_all(FIXTURES_DIR, config)

        output_path = tmp_path / "transactions.csv"
        write_transactions(txns, output_path)

        with open(output_path) as f:
            reader = csv.DictReader(f)
            dates = [row["date"] for row in reader]
            assert dates == sorted(dates)


class TestFolderAliases:
    """Test that folder_aliases resolves folder names to config keys."""

    def test_alias_resolves_to_config_key(self, tmp_path):
        """A folder named 'chase' should resolve to chase_checking via alias."""
        config = load_config(FIXTURES_DIR / "bank_configs.json")

        # Create a folder named "chase" (alias) with a copy of the fixture CSV
        alias_dir = tmp_path / "chase"
        alias_dir.mkdir()
        src_csv = FIXTURES_DIR / "chase_checking" / "chase_jan2025.csv"
        import shutil
        shutil.copy(src_csv, alias_dir / "chase_jan2025.csv")

        txns, _errors = ingest_all(tmp_path, config)
        assert len(txns) > 0
        assert all(t.account_name == "chase_checking" for t in txns)


class TestE2ECLI:
    """Test the CLI interface via subprocess."""

    def test_cli_success(self, tmp_path):
        output = tmp_path / "transactions.csv"
        result = subprocess.run(
            [
                sys.executable, "parse.py",
                "--input", str(FIXTURES_DIR),
                "--output", str(output),
                "--config", str(FIXTURES_DIR / "bank_configs.json"),
            ],
            capture_output=True,
            text=True,
            cwd=str(Path(__file__).parent.parent),
        )
        assert result.returncode == 0
        assert output.exists()
        assert "Done!" in result.stdout

    def test_cli_missing_input(self, tmp_path):
        result = subprocess.run(
            [
                sys.executable, "parse.py",
                "--input", str(tmp_path / "nonexistent"),
                "--output", str(tmp_path / "out.csv"),
                "--config", str(FIXTURES_DIR / "bank_configs.json"),
            ],
            capture_output=True,
            text=True,
            cwd=str(Path(__file__).parent.parent),
        )
        assert result.returncode == 1

    def test_cli_missing_config(self, tmp_path):
        result = subprocess.run(
            [
                sys.executable, "parse.py",
                "--input", str(FIXTURES_DIR),
                "--output", str(tmp_path / "out.csv"),
                "--config", str(tmp_path / "nonexistent.json"),
            ],
            capture_output=True,
            text=True,
            cwd=str(Path(__file__).parent.parent),
        )
        assert result.returncode == 1
