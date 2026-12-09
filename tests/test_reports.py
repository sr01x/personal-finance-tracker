"""Pytest unit and edge-case tests for src/reports.py."""

import json
import os
import sys

# Add project root to Python path so 'src' can be imported during test runs.
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.reports import (
    check_budget_status,
    get_all_months_summary,
    get_budget_alerts,
    get_category_spending,
    get_monthly_summary,
    load_budgets,
    plot_category_spending,
    plot_monthly_trend,
)
from src.tracker import load_transactions


# Verifies monthly totals, savings, savings rate, and category breakdown from a temp CSV.
def test_monthly_summary_and_category_spending(tmp_path) -> None:
    """Monthly summary and category spending compute accurate totals and percentages."""
    csv_file = tmp_path / "tx.csv"
    csv_file.write_text(
        "date,description,amount,category,type\n"
        "2026-10-01,Salary,50000,Salary,income\n"
        "2026-10-02,Rent,15000,Rent,expense\n"
        "2026-10-05,Swiggy,5000,Food,expense\n"
        "2026-11-01,Salary,50000,Salary,income\n"
        "2026-11-03,Uber,1000,Transport,expense\n",
        encoding="utf-8",
    )
    rows = load_transactions(str(csv_file))

    oct_summary = get_monthly_summary(rows, month="2026-10")
    assert oct_summary["income"] == 50000.0
    assert oct_summary["expense"] == 20000.0
    assert oct_summary["savings"] == 30000.0
    assert oct_summary["savings_rate"] == 60.0

    all_months = get_all_months_summary(rows)
    assert [m["month"] for m in all_months] == ["2026-10", "2026-11"]

    oct_categories = get_category_spending(rows, month="2026-10")
    assert oct_categories[0] == {"category": "Rent", "spent": 15000.0, "share_percent": 75.0}
    assert oct_categories[1] == {"category": "Food", "spent": 5000.0, "share_percent": 25.0}


# Verifies querying a month that has no transactions returns zeroes and empty lists safely.
def test_month_with_no_data(tmp_path) -> None:
    """A month with zero matching transactions returns 0 totals instead of crashing."""
    csv_file = tmp_path / "tx.csv"
    csv_file.write_text(
        "date,description,amount,category,type\n"
        "2026-10-01,Salary,50000,Salary,income\n",
        encoding="utf-8",
    )
    rows = load_transactions(str(csv_file))

    summary = get_monthly_summary(rows, month="2099-01")
    assert summary == {
        "month": "2099-01",
        "income": 0.0,
        "expense": 0.0,
        "savings": 0.0,
        "savings_rate": 0.0,
    }
    assert get_category_spending(rows, month="2099-01") == []


# Verifies zero income sets savings_rate to 0.0 without ZeroDivisionError.
def test_zero_income_no_division_by_zero(tmp_path) -> None:
    """Expenses with zero income compute negative savings and 0.0 savings_rate cleanly."""
    csv_file = tmp_path / "expenses_only.csv"
    csv_file.write_text(
        "date,description,amount,category,type\n"
        "2026-11-10,Dinner,600,Food,expense\n",
        encoding="utf-8",
    )
    rows = load_transactions(str(csv_file))

    summary = get_monthly_summary(rows, month="2026-11")
    assert summary["income"] == 0.0
    assert summary["expense"] == 600.0
    assert summary["savings"] == -600.0
    assert summary["savings_rate"] == 0.0


# Verifies empty transaction lists do not crash any reporting or plotting function.
def test_empty_transactions_reports_and_plots(tmp_path) -> None:
    """Empty data returns empty results and None for charts."""
    assert get_monthly_summary([])["income"] == 0.0
    assert get_all_months_summary([]) == []
    assert get_category_spending([]) == []
    assert plot_category_spending([], str(tmp_path / "cat.png")) is None
    assert plot_monthly_trend([], str(tmp_path / "trend.png")) is None


# Verifies budget vs actual calculations and alert thresholds at 80% and 100%.
def test_budget_alerts_at_80_and_100_percent(tmp_path) -> None:
    """Categories at >=80% show WARNING and >=100% show EXCEEDED alerts."""
    budgets_file = tmp_path / "budgets.json"
    budgets_file.write_text(
        json.dumps({"Food": 1000, "Bills": 1000, "Transport": 1000}),
        encoding="utf-8",
    )
    csv_file = tmp_path / "tx.csv"
    csv_file.write_text(
        "date,description,amount,category,type\n"
        "2026-11-01,Groceries,800,Food,expense\n"
        "2026-11-02,Electricity,1050,Bills,expense\n"
        "2026-11-03,Metro,500,Transport,expense\n",
        encoding="utf-8",
    )

    budgets = load_budgets(str(budgets_file))
    rows = load_transactions(str(csv_file))

    status = check_budget_status(rows, budgets, month="2026-11")
    by_cat = {row["category"]: row for row in status}

    assert by_cat["Food"]["status"] == "WARNING (80%+)"
    assert by_cat["Bills"]["status"] == "EXCEEDED (100%+)"
    assert by_cat["Transport"]["status"] == "OK"

    alerts = get_budget_alerts(status)
    assert len(alerts) == 2
    assert any("WARNING [80%+]" in a and "Food" in a for a in alerts)
    assert any("ALERT [100%+]" in a and "Bills" in a for a in alerts)


# Verifies missing or malformed budgets.json files return {} safely.
def test_load_budgets_missing_and_invalid_json(tmp_path) -> None:
    """Missing or broken JSON budget files return {} without crashing."""
    assert load_budgets(str(tmp_path / "missing_budgets.json")) == {}

    broken_json = tmp_path / "broken.json"
    broken_json.write_text("{bad json", encoding="utf-8")
    assert load_budgets(str(broken_json)) == {}


# Verifies chart functions write non-empty PNG files inside tmp_path.
def test_plot_charts_create_png_files_in_tmp_path(tmp_path) -> None:
    """Both chart functions save valid PNG files in the provided temporary path."""
    csv_file = tmp_path / "tx.csv"
    csv_file.write_text(
        "date,description,amount,category,type\n"
        "2026-11-01,Salary,50000,Salary,income\n"
        "2026-11-02,Rent,14000,Rent,expense\n"
        "2026-11-03,Swiggy,500,Food,expense\n",
        encoding="utf-8",
    )
    rows = load_transactions(str(csv_file))

    bar_path = tmp_path / "bar.png"
    trend_path = tmp_path / "trend.png"

    saved_bar = plot_category_spending(rows, output_path=str(bar_path), month="2026-11")
    saved_trend = plot_monthly_trend(rows, output_path=str(trend_path))

    assert saved_bar == str(bar_path)
    assert bar_path.exists() and bar_path.stat().st_size > 0
    assert saved_trend == str(trend_path)
    assert trend_path.exists() and trend_path.stat().st_size > 0
