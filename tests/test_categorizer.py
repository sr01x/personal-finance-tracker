"""Pytest unit tests for src/categorizer.py."""

import os
import shutil
import sys

# Add project root to Python path so 'src' can be imported during test runs.
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.categorizer import (
    CATEGORY_KEYWORDS,
    add_keyword,
    categorize_all,
    categorize_transaction,
)
from src.tracker import load_transactions


# Verifies case-insensitive keyword matching and priority for specific categories.
def test_keyword_matching_and_priority() -> None:
    """Descriptions match keywords regardless of case and respect specific rules."""
    assert categorize_transaction("SWIGGY DINNER BIRYANI") == "Food"
    assert categorize_transaction("Netflix Monthly Plan") == "Entertainment"
    assert categorize_transaction("Amazon Cashback Refund") == "Refund"
    assert categorize_transaction("UPI Transfer Cab Split Amit") == "UPI Transfer"


# Verifies short keywords match whole words only, never inside unrelated words.
def test_whole_word_matching_prevents_partial_matches() -> None:
    """Short keywords like 'ola' or 'pg' should not match inside 'cola' or 'lpg'."""
    assert categorize_transaction("Coca Cola Bottle") == "Uncategorized"
    assert categorize_transaction("Indane LPG Cylinder") == "Bills"
    assert categorize_transaction("Ola Cab Ride") == "Transport"
    assert categorize_transaction("PG Accommodation Monthly") == "Rent"
    assert categorize_transaction("Paying Guest Room") == "Rent"


# Verifies unknown or empty descriptions return 'Uncategorized'.
def test_uncategorized_for_unknown_and_empty() -> None:
    """Unknown, empty, or non-string descriptions safely return 'Uncategorized'."""
    assert categorize_transaction("Random Corner Store") == "Uncategorized"
    assert categorize_transaction("") == "Uncategorized"
    assert categorize_transaction("   ") == "Uncategorized"


# Verifies add_keyword on a copied mapping and checks all 67 sample rows via tmp_path.
def test_add_keyword_and_sample_copy_with_tmp_path(tmp_path) -> None:
    """Custom keywords work on a copied dictionary and sample rows categorize via tmp_path."""
    custom_keywords = {cat: list(words) for cat, words in CATEGORY_KEYWORDS.items()}
    assert categorize_transaction("KFC Zinger Meal", custom_keywords) == "Uncategorized"
    assert add_keyword("Food", "kfc", custom_keywords) is True
    assert categorize_transaction("KFC Zinger Meal", custom_keywords) == "Food"

    real_csv = os.path.join(PROJECT_ROOT, "data", "sample_transactions.csv")
    temp_csv = tmp_path / "sample_copy.csv"
    shutil.copy2(real_csv, temp_csv)

    rows = load_transactions(str(temp_csv))
    assert len(rows) == 67

    re_categorized = categorize_all(rows, overwrite=True)
    for original, updated in zip(rows, re_categorized):
        assert updated["category"] == original["category"]
