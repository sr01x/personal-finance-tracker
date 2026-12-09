"""Financial reporting, budget alerts, and chart generation module."""

import json
import os

import matplotlib

# Use 'Agg' backend so charts save directly to PNG files without opening a GUI window.
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

# Expected columns when building a DataFrame from transaction dictionaries.
REPORT_COLUMNS = ["date", "description", "amount", "category", "type"]


# Loads category-wise monthly budget limits from a JSON file safely.
def load_budgets(budgets_path: str) -> dict[str, float]:
    """Load monthly category budgets from a JSON file. Returns {} on error.

    Example:
        budgets = load_budgets("data/budgets.json")
    """
    if not os.path.exists(budgets_path):
        print(f"Budget file not found: '{budgets_path}'. Using empty budgets.")
        return {}

    try:
        with open(budgets_path, mode="r", encoding="utf-8") as file:
            raw_data = json.load(file)
    except (OSError, json.JSONDecodeError) as err:
        print(f"Could not read budgets from '{budgets_path}': {err}")
        return {}

    if not isinstance(raw_data, dict):
        print(f"Budget file '{budgets_path}' must contain a JSON object of category: amount.")
        return {}

    clean_budgets: dict[str, float] = {}
    for category, limit in raw_data.items():
        if isinstance(category, str) and category.strip():
            try:
                value = float(limit)
                if value >= 0:
                    clean_budgets[category.strip()] = round(value, 2)
            except (TypeError, ValueError):
                print(f"Skipping invalid budget limit for '{category}': {limit}")

    return clean_budgets


# Converts a list of transaction dictionaries into a clean pandas DataFrame with a 'month' column.
def transactions_to_dataframe(transactions: list[dict]) -> pd.DataFrame:
    """Convert transaction dicts to a clean pandas DataFrame.

    Example:
        df = transactions_to_dataframe(rows)
    """
    if not isinstance(transactions, list) or len(transactions) == 0:
        return pd.DataFrame(columns=REPORT_COLUMNS + ["month"])

    df = pd.DataFrame(transactions)

    # Ensure all required columns exist even if some dictionaries missed a field.
    for col in REPORT_COLUMNS:
        if col not in df.columns:
            df[col] = ""

    df["date"] = df["date"].astype(str).str.strip()
    df["description"] = df["description"].astype(str).str.strip()
    df["category"] = df["category"].astype(str).str.strip().replace("", "Uncategorized")
    df["type"] = df["type"].astype(str).str.strip().str.lower()

    # Safely convert amounts to numbers; invalid values become 0.0 instead of crashing.
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)

    # Extract YYYY-MM from date strings for easy monthly grouping.
    df["month"] = df["date"].str.slice(0, 7)
    return df


# Calculates income, expense, savings, and savings rate (%) for one month or all months combined.
def get_monthly_summary(transactions: list[dict], month: str | None = None) -> dict:
    """Compute income, expense, savings, and savings rate for a month (or overall if None).

    Example:
        summary = get_monthly_summary(rows, month="2026-11")
    """
    df = transactions_to_dataframe(transactions)
    label = month.strip() if isinstance(month, str) and month.strip() else "All Months"

    if month is not None and isinstance(month, str) and month.strip():
        df = df[df["month"] == month.strip()]

    if df.empty:
        return {
            "month": label,
            "income": 0.0,
            "expense": 0.0,
            "savings": 0.0,
            "savings_rate": 0.0,
        }

    total_income = float(df[df["type"] == "income"]["amount"].sum())
    total_expense = float(df[df["type"] == "expense"]["amount"].sum())
    savings = total_income - total_expense

    # Guard against division by zero when income is 0.
    savings_rate = (savings / total_income) * 100.0 if total_income > 0 else 0.0

    return {
        "month": label,
        "income": round(total_income, 2),
        "expense": round(total_expense, 2),
        "savings": round(savings, 2),
        "savings_rate": round(savings_rate, 2),
    }


# Computes monthly income, expense, savings, and savings rate for every month in the dataset.
def get_all_months_summary(transactions: list[dict]) -> list[dict]:
    """Return a chronologically sorted list of monthly summary dictionaries.

    Example:
        summaries = get_all_months_summary(rows)
    """
    df = transactions_to_dataframe(transactions)
    if df.empty:
        return []

    # Keep only valid YYYY-MM month strings and sort oldest to newest.
    months = sorted(m for m in df["month"].unique() if len(m) == 7 and m[4] == "-")
    return [get_monthly_summary(transactions, month=m) for m in months]


# Groups expenses by category (optionally for one month) and returns highest spending first.
def get_category_spending(transactions: list[dict], month: str | None = None) -> list[dict]:
    """Return category-wise expense totals and percentage shares.

    Example:
        spending = get_category_spending(rows, month="2026-11")
    """
    df = transactions_to_dataframe(transactions)
    if df.empty:
        return []

    expenses = df[df["type"] == "expense"]
    if month is not None and isinstance(month, str) and month.strip():
        expenses = expenses[expenses["month"] == month.strip()]

    if expenses.empty:
        return []

    grouped = expenses.groupby("category", as_index=False)["amount"].sum()
    grouped = grouped.sort_values(by="amount", ascending=False)
    total_spent = float(grouped["amount"].sum())

    results: list[dict] = []
    for _, row in grouped.iterrows():
        spent = float(row["amount"])
        share = (spent / total_spent) * 100.0 if total_spent > 0 else 0.0
        results.append(
            {
                "category": str(row["category"]),
                "spent": round(spent, 2),
                "share_percent": round(share, 2),
            }
        )

    return results


# Compares actual spending against budget limits and assigns OK, 80% WARNING, or 100% EXCEEDED status.
def check_budget_status(
    transactions: list[dict],
    budgets: dict[str, float],
    month: str | None = None,
) -> list[dict]:
    """Compare category spending against budgets and flag 80% and 100% alerts.

    Example:
        status_rows = check_budget_status(rows, budgets, month="2026-11")
    """
    if not isinstance(budgets, dict) or len(budgets) == 0:
        return []

    spending_rows = get_category_spending(transactions, month=month)
    # Build a lookup dictionary like {"Food": 4475.0, ...} for quick matching.
    spent_by_category = {item["category"]: item["spent"] for item in spending_rows}

    report_rows: list[dict] = []
    for category, limit in budgets.items():
        budget_limit = float(limit)
        actual_spent = float(spent_by_category.get(category, 0.0))
        remaining = budget_limit - actual_spent

        if budget_limit > 0:
            percent_used = (actual_spent / budget_limit) * 100.0
        else:
            percent_used = 100.0 if actual_spent > 0 else 0.0

        # Check 100% threshold first, then 80% warning threshold.
        if percent_used >= 100.0:
            status = "EXCEEDED (100%+)"
        elif percent_used >= 80.0:
            status = "WARNING (80%+)"
        else:
            status = "OK"

        report_rows.append(
            {
                "category": category,
                "budget": round(budget_limit, 2),
                "spent": round(actual_spent, 2),
                "remaining": round(remaining, 2),
                "percent_used": round(percent_used, 2),
                "status": status,
            }
        )

    return report_rows


# Builds readable warning messages for categories that reached 80% or 100% of their budget.
def get_budget_alerts(budget_status_rows: list[dict]) -> list[str]:
    """Extract human-friendly alert strings for 80% warning and 100% exceeded budgets.

    Example:
        alerts = get_budget_alerts(status_rows)
    """
    alerts: list[str] = []
    for row in budget_status_rows:
        pct = row.get("percent_used", 0.0)
        cat = row.get("category", "Unknown")
        spent = row.get("spent", 0.0)
        budget = row.get("budget", 0.0)

        if pct >= 100.0:
            alerts.append(
                f"ALERT [100%+]: '{cat}' spent Rs. {spent:.2f} / Rs. {budget:.2f} ({pct:.1f}%)"
            )
        elif pct >= 80.0:
            alerts.append(
                f"WARNING [80%+]: '{cat}' spent Rs. {spent:.2f} / Rs. {budget:.2f} ({pct:.1f}%)"
            )

    return alerts


# Saves a bar chart of category-wise spending as a PNG image inside outputs/.
def plot_category_spending(
    transactions: list[dict],
    output_path: str = "outputs/category_spending.png",
    month: str | None = None,
) -> str | None:
    """Create and save a bar chart of spending by category. Returns file path or None.

    Example:
        plot_category_spending(rows, "outputs/category_spending.png", month="2026-11")
    """
    spending_rows = get_category_spending(transactions, month=month)
    if not spending_rows:
        print("No expense data available to create category bar chart.")
        return None

    folder = os.path.dirname(output_path)
    if folder:
        os.makedirs(folder, exist_ok=True)

    categories = [item["category"] for item in spending_rows]
    amounts = [item["spent"] for item in spending_rows]

    plt.figure(figsize=(9, 5))
    bars = plt.bar(categories, amounts, color="#2b6cb0")

    # Show exact INR amount above each bar for easy reading.
    for bar in bars:
        height = bar.get_height()
        plt.text(
            bar.get_x() + bar.get_width() / 2,
            height,
            f"Rs.{height:,.0f}",
            ha="center",
            va="bottom",
            fontsize=8,
        )

    title_suffix = f" ({month})" if month else " (All Months)"
    plt.title(f"Spending by Category{title_suffix}")
    plt.xlabel("Category")
    plt.ylabel("Amount (INR)")
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    plt.savefig(output_path, dpi=150)
    plt.close()

    return output_path


# Saves a line chart comparing monthly income and expenses as a PNG image inside outputs/.
def plot_monthly_trend(
    transactions: list[dict],
    output_path: str = "outputs/monthly_trend.png",
) -> str | None:
    """Create and save a monthly income vs expense line chart. Returns file path or None.

    Example:
        plot_monthly_trend(rows, "outputs/monthly_trend.png")
    """
    monthly_rows = get_all_months_summary(transactions)
    if not monthly_rows:
        print("No monthly data available to create trend line chart.")
        return None

    folder = os.path.dirname(output_path)
    if folder:
        os.makedirs(folder, exist_ok=True)

    months = [item["month"] for item in monthly_rows]
    incomes = [item["income"] for item in monthly_rows]
    expenses = [item["expense"] for item in monthly_rows]

    plt.figure(figsize=(8, 5))
    plt.plot(months, incomes, marker="o", linewidth=2, color="#2f855a", label="Income")
    plt.plot(months, expenses, marker="o", linewidth=2, color="#c53030", label="Expense")

    plt.title("Monthly Income vs Expense Trend")
    plt.xlabel("Month")
    plt.ylabel("Amount (INR)")
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_path, dpi=150)
    plt.close()

    return output_path
