"""Pytest unit and edge-case tests for src/tracker.py."""

import os
import sys

import pytest

# Add project root to Python path so 'src' imports work when pytest runs from any directory.
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.tracker import (
    add_transaction,
    delete_transaction,
    edit_transaction,
    list_transactions,
    load_transactions,
    save_transactions,
    validate_amount,
    validate_date,
    validate_type,
)


# Verifies valid dates pass and invalid or empty dates raise ValueError.
def test_validate_date_valid_and_invalid() -> None:
    """Valid YYYY-MM-DD dates pass; wrong formats or impossible calendar days fail."""
    assert validate_date(" 2026-09-01 ") == "2026-09-01"

    with pytest.raises(ValueError):
        validate_date("01-09-2026")
    with pytest.raises(ValueError):
        validate_date("2026-02-30")
    with pytest.raises(ValueError):
        validate_date("")


# Verifies only strictly positive numeric amounts pass validation.
def test_validate_amount_rejects_negative_zero_and_text() -> None:
    """Negative, zero, boolean, and non-numeric amounts should raise ValueError."""
    assert validate_amount("420.5") == 420.5

    with pytest.raises(ValueError):
        validate_amount(-100)
    with pytest.raises(ValueError):
        validate_amount(0)
    with pytest.raises(ValueError):
        validate_amount("not-a-number")
    with pytest.raises(ValueError):
        validate_amount(True)


# Verifies transaction type only accepts 'income' or 'expense' (case-insensitive).
def test_validate_type_valid_and_invalid() -> None:
    """Type validation accepts income/expense and rejects other strings."""
    assert validate_type("Income") == "income"
    assert validate_type(" EXPENSE ") == "expense"

    with pytest.raises(ValueError):
        validate_type("refund")
    with pytest.raises(ValueError):
        validate_type("")


# Verifies loading valid CSV rows while skipping corrupted rows without crashing.
def test_load_csv_skips_invalid_rows(tmp_path) -> None:
    """load_transactions loads valid rows and safely skips bad rows in a temporary CSV."""
    csv_file = tmp_path / "mixed.csv"
    csv_file.write_text(
        "date,description,amount,category,type\n"
        "2026-10-01,Salary,50000,Salary,income\n"
        "2026-99-99,Bad Date,200,Food,expense\n"
        "2026-10-02,Negative Amount,-50,Food,expense\n"
        "2026-10-03,Swiggy Dinner,350,Food,expense\n",
        encoding="utf-8",
    )

    rows = load_transactions(str(csv_file))
    assert len(rows) == 2
    assert rows[0]["description"] == "Salary"
    assert rows[1]["amount"] == 350.0


# Verifies loading an empty CSV file returns an empty list cleanly.
def test_load_empty_csv(tmp_path) -> None:
    """An empty CSV file returns [] instead of crashing."""
    empty_file = tmp_path / "empty.csv"
    empty_file.write_text("", encoding="utf-8")

    assert load_transactions(str(empty_file)) == []


# Verifies loading a CSV missing required columns returns an empty list cleanly.
def test_load_csv_missing_columns(tmp_path) -> None:
    """A CSV missing required headers returns [] safely."""
    bad_cols_file = tmp_path / "bad_cols.csv"
    bad_cols_file.write_text("date,description,amount\n2026-10-01,Chai,20\n", encoding="utf-8")

    assert load_transactions(str(bad_cols_file)) == []


# Verifies loading a file path that does not exist returns an empty list cleanly.
def test_load_nonexistent_file(tmp_path) -> None:
    """A missing CSV path returns [] instead of raising FileNotFoundError."""
    missing_file = tmp_path / "does_not_exist.csv"
    assert load_transactions(str(missing_file)) == []


# Verifies add, list, edit, delete, and safe save round-trip in a temporary folder.
def test_add_edit_delete_and_save_roundtrip(tmp_path) -> None:
    """Adding, editing, deleting, and saving transactions works end-to-end."""
    csv_file = tmp_path / "tracker_test.csv"
    transactions: list[dict] = []

    added = add_transaction(transactions, "2026-11-01", "Swiggy Lunch", 250, "Food", "expense")
    assert added is not None
    assert len(transactions) == 1

    # Invalid add returns None and keeps list unchanged.
    assert add_transaction(transactions, "bad-date", "Coffee", -10, "Food", "expense") is None
    assert len(transactions) == 1

    edited = edit_transaction(transactions, 0, amount_value=320, description="Swiggy Lunch Combo")
    assert edited is not None
    assert transactions[0]["amount"] == 320.0
    assert transactions[0]["description"] == "Swiggy Lunch Combo"

    assert save_transactions(str(csv_file), transactions) is True
    reloaded = load_transactions(str(csv_file))
    assert len(reloaded) == 1
    assert reloaded[0]["amount"] == 320.0

    filtered = list_transactions(reloaded, month="2026-11", tx_type="expense")
    assert len(filtered) == 1

    removed = delete_transaction(transactions, 0)
    assert removed is not None
    assert removed["description"] == "Swiggy Lunch Combo"
    assert transactions == []


# Verifies out-of-range row indices fail safely for edit and delete.
def test_bad_row_index_edit_and_delete(tmp_path) -> None:
    """Bad indices like -1 or 99 return None without raising IndexError."""
    csv_file = tmp_path / "single.csv"
    csv_file.write_text(
        "date,description,amount,category,type\n"
        "2026-11-05,Metro Card,400,Transport,expense\n",
        encoding="utf-8",
    )
    rows = load_transactions(str(csv_file))

    assert edit_transaction(rows, -1, amount_value=500) is None
    assert edit_transaction(rows, 99, amount_value=500) is None
    assert delete_transaction(rows, -1) is None
    assert delete_transaction(rows, 99) is None
    assert len(rows) == 1
