import json

import pytest

from src.config import load_config


def test_load_valid_config(test_config_path):
    config = load_config(test_config_path)
    assert "chase_checking" in config
    assert "bofa_savings" in config
    assert "amex_cc" in config
    assert config["chase_checking"]["bank_name"] == "Chase"
    assert config["chase_checking"]["file_type"] == "csv"


def test_config_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_config(tmp_path / "nonexistent.json")


def test_config_missing_required_key(tmp_path):
    bad_config = {"test_account": {"bank_name": "Test"}}
    config_file = tmp_path / "bad.json"
    config_file.write_text(json.dumps(bad_config))
    with pytest.raises(ValueError, match="missing required key: 'file_type'"):
        load_config(config_file)


def test_config_invalid_file_type(tmp_path):
    bad_config = {"test_account": {"bank_name": "Test", "file_type": "xlsx"}}
    config_file = tmp_path / "bad.json"
    config_file.write_text(json.dumps(bad_config))
    with pytest.raises(ValueError, match="invalid file_type"):
        load_config(config_file)


def test_config_csv_missing_csv_block(tmp_path):
    bad_config = {"test_account": {"bank_name": "Test", "file_type": "csv"}}
    config_file = tmp_path / "bad.json"
    config_file.write_text(json.dumps(bad_config))
    with pytest.raises(ValueError, match="must have a 'csv' block"):
        load_config(config_file)


def test_config_csv_missing_amount_column(tmp_path):
    bad_config = {
        "test_account": {
            "bank_name": "Test",
            "file_type": "csv",
            "csv": {
                "date_column": "Date",
                "description_column": "Desc",
                "date_format": "%m/%d/%Y",
                "amount_sign_convention": "negative_is_debit",
            },
        }
    }
    config_file = tmp_path / "bad.json"
    config_file.write_text(json.dumps(bad_config))
    with pytest.raises(ValueError, match="missing: 'amount_column'"):
        load_config(config_file)
