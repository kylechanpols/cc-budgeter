from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def fixtures_dir():
    return FIXTURES_DIR


@pytest.fixture
def test_config_path():
    return FIXTURES_DIR / "bank_configs.json"


@pytest.fixture
def chase_csv_path():
    return FIXTURES_DIR / "chase_checking" / "chase_jan2025.csv"


@pytest.fixture
def bofa_csv_path():
    return FIXTURES_DIR / "bofa_savings" / "bofa_jan2025.csv"
