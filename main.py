"""Command-line interface (CLI) for the Personal Finance Tracker application."""

import argparse
from datetime import datetime
import os

from tabulate import tabulate

from src.categorizer import categorize_transaction
from src.reports import (
    check_budget_status,
    get_budget_alerts,
    get_category_spending,
    get_monthly_summary,
    load_budgets,
    plot_category_spending,
    plot_monthly_trend,
)
from src.tracker import (
    add_transaction,
    delete_transaction,
    edit_transaction,
    load_transactions,
    save_transactions,
    validate_amount,
    validate_date,
    validate_type,
)

# Default file paths anchored to the project folder so 'python main.py' works from anywhere.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CSV_PATH = os.path.join(BASE_DIR, "data", "sample_transactions.csv")
DEFAULT_BUDGETS_PATH = os.path.join(BASE_DIR, "data", "budgets.json")
DEFAULT_OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")


# Reads command-line arguments like --file and --month using argparse.
def parse_arguments(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse optional CLI flags for CSV file, budgets file, month report, and outputs folder."""
    parser = argparse.ArgumentParser(
        description="Personal Finance Tracker CLI - manage transactions and generate spending reports."
    )
    parser.add_argument(
        "--file",
        default=DEFAULT_CSV_PATH,
        help="Path to the transactions CSV file (default: data/sample_transactions.csv).",
    )
    parser.add_argument(
        "--budgets",
        default=DEFAULT_BUDGETS_PATH,
        help="Path to the budgets JSON file (default: data/budgets.json).",
    )
    parser.add_argument(
        "--month",
        default=None,
        help="Optional month (YYYY-MM) to print a monthly report directly and exit.",
    )
    parser.add_argument(
        "--output-dir",
        default=DEFAULT_OUTPUT_DIR,
        help="Folder where exported reports and PNG charts are saved (default: outputs).",
    )
    return parser.parse_args(argv)


# Checks whether a string matches the YYYY-MM month format.
def is_valid_month(month_text: str) -> bool:
    """Return True if month_text is a valid YYYY-MM string."""
    if not isinstance(month_text, str) or not month_text.strip():
        return False
    try:
        datetime.strptime(month_text.strip(), "%Y-%m")
        return True
    except ValueError:
        return False


# Repeatedly asks the user for a valid YYYY-MM-DD date until accepted (or blank if allowed).
def prompt_valid_date(
    prompt_text: str,
    allow_blank: bool = False,
    default_value: str | None = None,
) -> str | None:
    """Prompt the user until a valid YYYY-MM-DD date is entered."""
    while True:
        user_input = input(prompt_text).strip()
        if allow_blank and user_input == "":
            return default_value
        try:
            return validate_date(user_input)
        except ValueError as err:
            print(f"  {err}")


# Repeatedly asks the user for a positive number amount until accepted (or blank if allowed).
def prompt_valid_amount(
    prompt_text: str,
    allow_blank: bool = False,
    default_value: float | None = None,
) -> float | None:
    """Prompt the user until a positive numeric amount is entered."""
    while True:
        user_input = input(prompt_text).strip()
        if allow_blank and user_input == "":
            return default_value
        try:
            return validate_amount(user_input)
        except ValueError as err:
            print(f"  {err}")


# Repeatedly asks the user for 'income' or 'expense' until accepted (or blank if allowed).
def prompt_valid_type(
    prompt_text: str,
    allow_blank: bool = False,
    default_value: str | None = None,
) -> str | None:
    """Prompt the user until 'income' or 'expense' is entered."""
    while True:
        user_input = input(prompt_text).strip()
        if allow_blank and user_input == "":
            return default_value
        try:
            return validate_type(user_input)
        except ValueError as err:
            print(f"  {err}")


# Repeatedly asks the user for non-empty text such as a transaction description.
def prompt_non_empty_text(
    prompt_text: str,
    allow_blank: bool = False,
    default_value: str | None = None,
) -> str | None:
    """Prompt the user until non-empty text is entered (or return default_value if blank allowed)."""
    while True:
        user_input = input(prompt_text).strip()
        if user_input:
            return user_input
        if allow_blank:
            return default_value
        print("  Input cannot be empty. Please try again.")


# Asks for an optional YYYY-MM month filter and returns None if left empty.
def prompt_optional_month(
    prompt_text: str = "Enter month (YYYY-MM) or press Enter for all months: ",
) -> str | None:
    """Prompt for an optional YYYY-MM month string, re-asking if format is invalid."""
    while True:
        user_input = input(prompt_text).strip()
        if user_input == "":
            return None
        if is_valid_month(user_input):
            return user_input
        print(f"  Invalid month '{user_input}'. Please use YYYY-MM format (example: 2026-11).")


# Asks for a 1-based row number and converts it to a 0-based list index (or None to cancel).
def prompt_row_number(max_rows: int, action_name: str) -> int | None:
    """Prompt for a 1-based row number (1..max_rows) or 0 to cancel; returns 0-based index."""
    while True:
        user_input = input(
            f"Enter row number to {action_name} (1-{max_rows}, or 0 to cancel): "
        ).strip()
        try:
            row_num = int(user_input)
        except ValueError:
            print("  Please enter a valid whole number.")
            continue

        if row_num == 0:
            return None

        if 1 <= row_num <= max_rows:
            # Convert 1-based row number shown to the user into Python's 0-based list index.
            return row_num - 1

        print(f"  Row number out of range. Please choose between 1 and {max_rows} (or 0 to cancel).")


# Prints transactions in a clean tabulate table with 1-based row numbers.
def display_transactions_table(
    transactions: list[dict],
    month: str | None = None,
    tx_type: str | None = None,
) -> None:
    """Display transactions in a formatted table using 1-based row numbers."""
    table_rows = []
    # Keep the original 1-based row number so Edit/Delete always match what the user sees.
    for row_num, tx in enumerate(transactions, start=1):
        if month and not tx["date"].startswith(month):
            continue
        if tx_type and tx["type"] != tx_type:
            continue
        table_rows.append(
            [
                row_num,
                tx["date"],
                tx["description"],
                f"Rs. {tx['amount']:,.2f}",
                tx["category"],
                tx["type"],
            ]
        )

    if not table_rows:
        print("\nNo matching transactions found.")
        return

    print()
    print(
        tabulate(
            table_rows,
            headers=["#", "Date", "Description", "Amount", "Category", "Type"],
            tablefmt="grid",
        )
    )


# Guides the user to add a new transaction, suggesting a category when left blank, and saves it.
def handle_add_transaction(transactions: list[dict], file_path: str) -> None:
    """Prompt for transaction details, auto-suggest category if blank, add, and save."""
    print("\n--- Add New Transaction ---")
    date_text = prompt_valid_date("Date (YYYY-MM-DD): ")
    description = prompt_non_empty_text("Description: ")
    amount_value = prompt_valid_amount("Amount (INR): ")
    tx_type = prompt_valid_type("Type (income/expense): ")

    # Use the categorizer to suggest a category from the description.
    suggested_category = categorize_transaction(description or "")
    category_input = input(
        f"Category (press Enter to use suggested '{suggested_category}'): "
    ).strip()
    final_category = category_input if category_input else suggested_category

    added = add_transaction(
        transactions,
        date_text=date_text or "",
        description=description or "",
        amount_value=amount_value or 0,
        category=final_category,
        tx_type=tx_type or "expense",
    )
    if added is not None and save_transactions(file_path, transactions):
        print(f"Added transaction #{len(transactions)} ({added['category']}) and saved to CSV.")


# Lists transactions with optional month and type filters chosen by the user.
def handle_list_transactions(transactions: list[dict]) -> None:
    """Prompt for optional filters and display the transactions table."""
    print("\n--- List Transactions ---")
    if not transactions:
        print("No transactions found.")
        return

    month_filter = prompt_optional_month()
    type_filter = prompt_valid_type(
        "Filter by type (income/expense, or press Enter for both): ",
        allow_blank=True,
        default_value=None,
    )
    display_transactions_table(transactions, month=month_filter, tx_type=type_filter)


# Lets the user pick a transaction by 1-based row number, update fields, and save safely.
def handle_edit_transaction(transactions: list[dict], file_path: str) -> None:
    """Display transactions, edit a chosen row, and save changes."""
    print("\n--- Edit Transaction ---")
    if not transactions:
        print("No transactions available to edit.")
        return

    display_transactions_table(transactions)
    index = prompt_row_number(len(transactions), "edit")
    if index is None:
        print("Edit cancelled.")
        return

    current = transactions[index]
    print("Press Enter on any field to keep its current value.")

    new_date = prompt_valid_date(f"Date [{current['date']}]: ", allow_blank=True, default_value=None)
    new_desc = prompt_non_empty_text(
        f"Description [{current['description']}]: ", allow_blank=True, default_value=None
    )
    new_amount = prompt_valid_amount(
        f"Amount [{current['amount']}]: ", allow_blank=True, default_value=None
    )
    new_cat_input = input(f"Category [{current['category']}]: ").strip()
    new_cat = new_cat_input if new_cat_input else None
    new_type = prompt_valid_type(
        f"Type [{current['type']}]: ", allow_blank=True, default_value=None
    )

    updated = edit_transaction(
        transactions,
        index=index,
        date_text=new_date,
        description=new_desc,
        amount_value=new_amount,
        category=new_cat,
        tx_type=new_type,
    )
    if updated is not None and save_transactions(file_path, transactions):
        print(f"Updated transaction #{index + 1} and saved to CSV.")


# Lets the user pick a transaction by 1-based row number, confirms deletion, and saves safely.
def handle_delete_transaction(transactions: list[dict], file_path: str) -> None:
    """Display transactions, ask confirmation, delete a chosen row, and save."""
    print("\n--- Delete Transaction ---")
    if not transactions:
        print("No transactions available to delete.")
        return

    display_transactions_table(transactions)
    index = prompt_row_number(len(transactions), "delete")
    if index is None:
        print("Delete cancelled.")
        return

    selected = transactions[index]
    print(
        f"Selected #{index + 1}: {selected['date']} | {selected['description']} | "
        f"Rs. {selected['amount']:,.2f} | {selected['category']} | {selected['type']}"
    )
    confirm = input("Are you sure you want to delete this transaction? (yes/no): ").strip().lower()
    if confirm not in {"yes", "y"}:
        print("Delete cancelled.")
        return

    removed = delete_transaction(transactions, index)
    if removed is not None and save_transactions(file_path, transactions):
        print(f"Deleted transaction '{removed['description']}' and saved to CSV.")


# Formats monthly summary, category spending, budget status, and alerts as tabulate text.
def build_report_text(
    transactions: list[dict],
    budgets: dict[str, float],
    month: str | None = None,
) -> str:
    """Build a formatted text report containing summary, category, and budget tables."""
    summary = get_monthly_summary(transactions, month=month)
    categories = get_category_spending(transactions, month=month)
    budget_rows = check_budget_status(transactions, budgets, month=month)
    alerts = get_budget_alerts(budget_rows)

    lines: list[str] = []
    lines.append(f"=== Monthly Report ({summary['month']}) ===")
    summary_table = [
        [
            summary["month"],
            f"Rs. {summary['income']:,.2f}",
            f"Rs. {summary['expense']:,.2f}",
            f"Rs. {summary['savings']:,.2f}",
            f"{summary['savings_rate']:.2f}%",
        ]
    ]
    lines.append(
        tabulate(
            summary_table,
            headers=["Period", "Income", "Expense", "Savings", "Savings Rate"],
            tablefmt="grid",
        )
    )

    lines.append("\n--- Category-wise Spending ---")
    if categories:
        cat_table = [
            [item["category"], f"Rs. {item['spent']:,.2f}", f"{item['share_percent']:.2f}%"]
            for item in categories
        ]
        lines.append(
            tabulate(cat_table, headers=["Category", "Spent", "Share"], tablefmt="grid")
        )
    else:
        lines.append("No expense transactions found for this period.")

    if budget_rows:
        lines.append("\n--- Budget vs Actual ---")
        b_table = [
            [
                row["category"],
                f"Rs. {row['budget']:,.2f}",
                f"Rs. {row['spent']:,.2f}",
                f"Rs. {row['remaining']:,.2f}",
                f"{row['percent_used']:.1f}%",
                row["status"],
            ]
            for row in budget_rows
        ]
        lines.append(
            tabulate(
                b_table,
                headers=["Category", "Budget", "Spent", "Remaining", "Used %", "Status"],
                tablefmt="grid",
            )
        )

    if alerts:
        lines.append("\n--- Budget Alerts ---")
        for alert in alerts:
            lines.append(f"* {alert}")

    return "\n".join(lines)


# Prints the monthly summary, category breakdown, and budget alerts in tabulate format.
def handle_monthly_report(
    transactions: list[dict],
    budgets: dict[str, float],
    month: str | None = None,
) -> None:
    """Display the monthly spending report and alerts."""
    print("\n--- Monthly Report ---")
    chosen_month = month if month is not None else prompt_optional_month()
    print()
    print(build_report_text(transactions, budgets, month=chosen_month))


# Prints the budget vs actual table and 80%/100% alerts for a chosen month.
def handle_budget_status(transactions: list[dict], budgets: dict[str, float]) -> None:
    """Display budget vs actual spending and budget alerts for a selected month."""
    print("\n--- Budget Status ---")
    if not budgets:
        print("No budgets loaded. Please check data/budgets.json.")
        return

    chosen_month = prompt_optional_month(
        "Enter month (YYYY-MM) for budget check, or press Enter for all months: "
    )
    status_rows = check_budget_status(transactions, budgets, month=chosen_month)
    table_data = [
        [
            row["category"],
            f"Rs. {row['budget']:,.2f}",
            f"Rs. {row['spent']:,.2f}",
            f"Rs. {row['remaining']:,.2f}",
            f"{row['percent_used']:.1f}%",
            row["status"],
        ]
        for row in status_rows
    ]
    print()
    print(
        tabulate(
            table_data,
            headers=["Category", "Budget", "Spent", "Remaining", "Used %", "Status"],
            tablefmt="grid",
        )
    )

    alerts = get_budget_alerts(status_rows)
    if alerts:
        print("\nBudget Alerts:")
        for alert in alerts:
            print(f"  - {alert}")
    else:
        print("\nAll categories are within 80% of budget.")


# Saves a formatted text report and two PNG charts into the outputs/ folder.
def handle_export_report(
    transactions: list[dict],
    budgets: dict[str, float],
    output_dir: str,
) -> None:
    """Export text summary report and PNG charts to the output folder."""
    print("\n--- Export Report ---")
    if not transactions:
        print("No transactions available to export.")
        return

    chosen_month = prompt_optional_month()
    label = chosen_month if chosen_month else "all_months"

    os.makedirs(output_dir, exist_ok=True)
    report_path = os.path.join(output_dir, f"report_{label}.txt")
    bar_path = os.path.join(output_dir, "category_spending.png")
    trend_path = os.path.join(output_dir, "monthly_trend.png")

    report_text = build_report_text(transactions, budgets, month=chosen_month)
    try:
        with open(report_path, mode="w", encoding="utf-8") as file:
            file.write(report_text + "\n")
        print(f"Saved text report: {report_path}")
    except OSError as err:
        print(f"Could not save text report: {err}")

    saved_bar = plot_category_spending(transactions, output_path=bar_path, month=chosen_month)
    if saved_bar:
        print(f"Saved category bar chart: {saved_bar}")

    saved_trend = plot_monthly_trend(transactions, output_path=trend_path)
    if saved_trend:
        print(f"Saved monthly trend chart: {saved_trend}")


# Displays the main CLI menu choices.
def print_menu() -> None:
    """Print the interactive CLI menu."""
    print("\n==============================")
    print("   Personal Finance Tracker   ")
    print("==============================")
    print("1. Add transaction")
    print("2. List transactions")
    print("3. Edit transaction")
    print("4. Delete transaction")
    print("5. Monthly report")
    print("6. Budget status")
    print("7. Export report")
    print("8. Exit")


# Runs either direct --month report mode or the interactive menu loop safely.
def run_cli(
    file_path: str,
    budgets_path: str,
    output_dir: str,
    report_month: str | None = None,
) -> None:
    """Run the Personal Finance Tracker CLI application."""
    transactions = load_transactions(file_path)
    budgets = load_budgets(budgets_path)

    # If --month was supplied on the command line, show that report, save charts, and exit.
    if report_month is not None:
        if not is_valid_month(report_month):
            print(
                f"Invalid --month '{report_month}'. Please use YYYY-MM format (example: 2026-11)."
            )
            return
        clean_month = report_month.strip()
        print(build_report_text(transactions, budgets, month=clean_month))
        saved_bar = plot_category_spending(
            transactions,
            output_path=os.path.join(output_dir, "category_spending.png"),
            month=clean_month,
        )
        saved_trend = plot_monthly_trend(
            transactions,
            output_path=os.path.join(output_dir, "monthly_trend.png"),
        )
        if saved_bar:
            print(f"\nSaved category bar chart: {saved_bar}")
        if saved_trend:
            print(f"Saved monthly trend chart: {saved_trend}")
        return

    print(f"Loaded {len(transactions)} transaction(s) from '{file_path}'.")

    try:
        while True:
            print_menu()
            choice = input("Choose an option (1-8): ").strip()

            if choice == "1":
                handle_add_transaction(transactions, file_path)
            elif choice == "2":
                handle_list_transactions(transactions)
            elif choice == "3":
                handle_edit_transaction(transactions, file_path)
            elif choice == "4":
                handle_delete_transaction(transactions, file_path)
            elif choice == "5":
                handle_monthly_report(transactions, budgets)
            elif choice == "6":
                handle_budget_status(transactions, budgets)
            elif choice == "7":
                handle_export_report(transactions, budgets, output_dir)
            elif choice == "8":
                print("Goodbye!")
                break
            else:
                print("Invalid choice. Please enter a number from 1 to 8.")
    except (KeyboardInterrupt, EOFError):
        print("\nExiting Personal Finance Tracker. Goodbye!")


# Entry point of the application when executed from the terminal.
def main() -> None:
    """Parse CLI arguments and start the Personal Finance Tracker."""
    args = parse_arguments()
    run_cli(
        file_path=args.file,
        budgets_path=args.budgets,
        output_dir=args.output_dir,
        report_month=args.month,
    )


if __name__ == "__main__":
    main()
