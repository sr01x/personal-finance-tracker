"""Core transaction management module using Python's built-in csv and datetime modules."""

import csv
import os
from datetime import datetime

# Expected column names in the transactions CSV file.
CSV_COLUMNS = ["date", "description", "amount", "category", "type"]

# Allowed transaction types.
VALID_TYPES = {"income", "expense"}


# Checks that a date string follows YYYY-MM-DD format and returns the cleaned string.
def validate_date(date_text: str) -> str:
    """Validate and return a date string in YYYY-MM-DD format.

    Example:
        validate_date("2026-09-01") -> "2026-09-01"
    """
    if not isinstance(date_text, str) or not date_text.strip():
        raise ValueError("Date cannot be empty. Please use YYYY-MM-DD format.")

    cleaned = date_text.strip()
    try:
        # Try parsing the date; raises ValueError if format or calendar day is invalid.
        parsed = datetime.strptime(cleaned, "%Y-%m-%d")
    except ValueError as err:
        raise ValueError(
            f"Invalid date '{cleaned}'. Please use YYYY-MM-DD format (example: 2026-09-15)."
        ) from err

    return parsed.strftime("%Y-%m-%d")


# Checks that an amount is a valid positive number and rounds it to 2 decimal places.
def validate_amount(amount_value: float | int | str) -> float:
    """Validate that an amount is a positive number and return it as a float.

    Example:
        validate_amount("420.50") -> 420.5
    """
    if isinstance(amount_value, bool):
        raise ValueError("Amount must be a number, not True/False.")

    try:
        amount = float(amount_value)
    except (TypeError, ValueError) as err:
        raise ValueError(f"Invalid amount '{amount_value}'. Please enter a valid number.") from err

    # Reject NaN (amount != amount), infinity, zero, and negative numbers.
    if amount != amount or amount == float("inf") or amount == float("-inf") or amount <= 0:
        raise ValueError(f"Amount must be greater than 0 (got '{amount_value}').")

    return round(amount, 2)


# Checks that the transaction type is either 'income' or 'expense'.
def validate_type(tx_type: str) -> str:
    """Validate and return a lowercase transaction type ('income' or 'expense').

    Example:
        validate_type("Expense") -> "expense"
    """
    if not isinstance(tx_type, str) or not tx_type.strip():
        raise ValueError("Transaction type cannot be empty. Use 'income' or 'expense'.")

    cleaned = tx_type.strip().lower()
    if cleaned not in VALID_TYPES:
        raise ValueError(f"Invalid type '{tx_type}'. Must be 'income' or 'expense'.")

    return cleaned


# Validates all five fields of a transaction and returns a clean dictionary.
def validate_transaction(
    date_text: str,
    description: str,
    amount_value: float | int | str,
    category: str,
    tx_type: str,
) -> dict:
    """Validate all transaction fields and return a normalized dictionary.

    Example:
        validate_transaction("2026-09-03", "Swiggy", 420, "Food", "expense")
    """
    clean_date = validate_date(date_text)

    if not isinstance(description, str) or not description.strip():
        raise ValueError("Description cannot be empty.")
    clean_description = description.strip()

    clean_amount = validate_amount(amount_value)

    # Default to 'Uncategorized' if no category text is provided.
    clean_category = category.strip() if isinstance(category, str) and category.strip() else "Uncategorized"
    clean_type = validate_type(tx_type)

    return {
        "date": clean_date,
        "description": clean_description,
        "amount": clean_amount,
        "category": clean_category,
        "type": clean_type,
    }


# Reads transactions from a CSV file, validates each row, and skips invalid rows safely.
def load_transactions(file_path: str) -> list[dict]:
    """Load and validate transactions from a CSV file.

    Example:
        rows = load_transactions("data/sample_transactions.csv")
    """
    if not os.path.exists(file_path):
        print(f"File not found: '{file_path}'. Starting with an empty transaction list.")
        return []

    transactions: list[dict] = []
    try:
        # newline="" prevents extra blank line issues when reading CSV files on Windows.
        with open(file_path, mode="r", encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)

            # Handle empty files or files missing required header columns.
            if not reader.fieldnames:
                print(f"CSV file '{file_path}' is empty.")
                return []

            missing_cols = [col for col in CSV_COLUMNS if col not in reader.fieldnames]
            if missing_cols:
                print(f"CSV file '{file_path}' is missing required columns: {missing_cols}")
                return []

            # Start row numbering at 2 because row 1 is the CSV header.
            for row_num, row in enumerate(reader, start=2):
                try:
                    clean_row = validate_transaction(
                        date_text=row.get("date", ""),
                        description=row.get("description", ""),
                        amount_value=row.get("amount", ""),
                        category=row.get("category", ""),
                        tx_type=row.get("type", ""),
                    )
                    transactions.append(clean_row)
                except ValueError as err:
                    print(f"Skipping invalid row {row_num}: {err}")
    except OSError as err:
        print(f"Could not read file '{file_path}': {err}")
        return []

    return transactions


# Safely writes all transactions to a temporary file first, then replaces the target CSV file.
def save_transactions(file_path: str, transactions: list[dict]) -> bool:
    """Safely save transactions to a CSV file using a temporary file.

    Example:
        save_transactions("data/sample_transactions.csv", rows) -> True
    """
    folder = os.path.dirname(file_path)
    temp_path = f"{file_path}.tmp"

    try:
        # Create the parent folder if it does not exist yet.
        if folder:
            os.makedirs(folder, exist_ok=True)

        # Write to a temporary file first so the original file stays safe if writing fails.
        with open(temp_path, mode="w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=CSV_COLUMNS)
            writer.writeheader()
            for tx in transactions:
                writer.writerow({col: tx.get(col, "") for col in CSV_COLUMNS})

        # Atomically replace the old CSV file with the newly written temporary file.
        os.replace(temp_path, file_path)
        return True
    except OSError as err:
        print(f"Could not save transactions to '{file_path}': {err}")
        if os.path.exists(temp_path):
            os.remove(temp_path)
        return False


# Validates a new transaction and appends it to the in-memory transactions list.
def add_transaction(
    transactions: list[dict],
    date_text: str,
    description: str,
    amount_value: float | int | str,
    category: str,
    tx_type: str,
) -> dict | None:
    """Validate and add a new transaction to the list. Returns the new dict or None on error.

    Example:
        add_transaction(rows, "2026-11-30", "Chai", 40, "Food", "expense")
    """
    try:
        new_tx = validate_transaction(date_text, description, amount_value, category, tx_type)
    except ValueError as err:
        print(f"Error adding transaction: {err}")
        return None

    transactions.append(new_tx)
    return new_tx


# Filters and returns transactions optionally by month (YYYY-MM) and/or type ('income'/'expense').
def list_transactions(
    transactions: list[dict],
    month: str | None = None,
    tx_type: str | None = None,
) -> list[dict]:
    """Return transactions matching optional month (YYYY-MM) and type filters.

    Example:
        list_transactions(rows, month="2026-10", tx_type="expense")
    """
    filtered = list(transactions)

    if month is not None:
        clean_month = month.strip()
        try:
            # Verify the month filter follows YYYY-MM format.
            datetime.strptime(clean_month, "%Y-%m")
        except ValueError:
            print(f"Invalid month filter '{month}'. Please use YYYY-MM format (example: 2026-10).")
            return []
        filtered = [tx for tx in filtered if tx["date"].startswith(clean_month)]

    if tx_type is not None:
        try:
            clean_type = validate_type(tx_type)
        except ValueError as err:
            print(f"Invalid type filter: {err}")
            return []
        filtered = [tx for tx in filtered if tx["type"] == clean_type]

    return filtered


# Updates selected fields of an existing transaction at the given 0-based list index.
def edit_transaction(
    transactions: list[dict],
    index: int,
    date_text: str | None = None,
    description: str | None = None,
    amount_value: float | int | str | None = None,
    category: str | None = None,
    tx_type: str | None = None,
) -> dict | None:
    """Edit an existing transaction at 0-based index. Returns updated dict or None on error.

    Example:
        edit_transaction(rows, 0, amount_value=500, description="Updated Dinner")
    """
    if not isinstance(index, int) or index < 0 or index >= len(transactions):
        print(f"Invalid transaction index {index}. Valid range is 0 to {len(transactions) - 1}.")
        return None

    current = transactions[index]

    try:
        # Keep the existing field value whenever a parameter is passed as None.
        updated = validate_transaction(
            date_text=current["date"] if date_text is None else date_text,
            description=current["description"] if description is None else description,
            amount_value=current["amount"] if amount_value is None else amount_value,
            category=current["category"] if category is None else category,
            tx_type=current["type"] if tx_type is None else tx_type,
        )
    except ValueError as err:
        print(f"Error editing transaction: {err}")
        return None

    transactions[index] = updated
    return updated


# Removes and returns the transaction at the given 0-based list index.
def delete_transaction(transactions: list[dict], index: int) -> dict | None:
    """Delete a transaction at 0-based index. Returns removed dict or None on error.

    Example:
        delete_transaction(rows, 0)
    """
    if not isinstance(index, int) or index < 0 or index >= len(transactions):
        print(f"Invalid transaction index {index}. Valid range is 0 to {len(transactions) - 1}.")
        return None

    return transactions.pop(index)
