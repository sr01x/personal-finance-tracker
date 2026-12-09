# Project Write-Up: Personal Finance Tracker (CLI)

## 1. Problem
Students and young earners make dozens of small daily digital payments (Swiggy, Zomato, Uber, UPI transfers, subscriptions, utility bills). Because transactions are spread across apps, it is hard to see how much was spent per category each month, how much was actually saved, and whether spending is about to cross monthly limits.

## 2. Why It Matters
Without regular tracking, small daily expenses quietly add up and reduce monthly savings. A lightweight, offline tool that summarizes spending, warns before budgets run out, and visualizes monthly trends builds practical budgeting awareness without needing paid apps or sharing private bank logins online.

## 3. Approach
The project is split into three small, single-responsibility modules under `src/` and one CLI entry point (`main.py`):
1. **Core Storage (`src/tracker.py`):** Loads, validates, lists, adds, edits, deletes, and safely saves transactions in CSV format.
2. **Auto-Categorizer (`src/categorizer.py`):** Matches transaction descriptions against a keyword dictionary to suggest categories automatically.
3. **Reporting & Charts (`src/reports.py`):** Computes monthly totals, savings rates, category breakdowns, 80%/100% budget alerts, and saves PNG charts.
4. **CLI (`main.py`):** Ties all modules together with a validated interactive menu, `tabulate` tables, and `argparse` flags (`--file`, `--month`).

## 4. Tech Choices and Why
- **Python `csv`, `datetime`, and `os` (Standard Library):** Keeps data human-readable, checks calendar dates accurately (`YYYY-MM-DD`), and protects CSV files using temporary-file writes plus `os.replace()`.
- **Regular Expressions (`re`):** Enables fast, case-insensitive whole-word matching for keywords without external NLP dependencies.
- **`pandas` and `json`:** Simplifies grouping expenses by month/category while reading flexible monthly budget thresholds from `data/budgets.json`.
- **`matplotlib` (with `Agg` backend):** Generates clean bar and line PNG charts directly to disk without needing a GUI window.
- **`tabulate` and `argparse`:** Displays neat terminal tables and supports direct CLI flags (`--file`, `--month`).
- **`pytest` with `tmp_path`:** Automates testing across edge cases without touching real data files.

## 5. Results
- Built and tested with **67 realistic Indian transactions** spanning three months (`2026-09`, `2026-10`, `2026-11`).
- Generates accurate monthly metrics (for example, `2026-11`: Rs. 61,280 income, Rs. 30,984 expense, Rs. 30,296 savings, 49.44% savings rate) and triggers clear **80% warning** and **100% exceeded** alerts.
- Exports readable `.txt` summaries and two PNG charts (`category_spending*.png` and `monthly_trend.png`).
- **20 automated `pytest` tests** pass, covering validation, CRUD operations, categorizer edge cases, zero-income handling, and chart creation.

## 6. Challenges and How They Were Solved
- **The `"pg"` inside `"lpg"` Substring Bug:** Initially, keyword matching used simple substring search (`keyword in text`). When testing all 67 sample rows, `"Indane LPG Gas Cylinder"` unexpectedly matched `"pg"` (Paying Guest) inside `"Rent"` instead of `"Bills"`. Similarly, `"ola"` could match inside `"cola"`. **Solution:** Replaced plain substring matching with regular expression word boundaries (`\b...\b` via `re.escape`), while keeping `"paying guest"` alongside `"pg"` under `"Rent"`. After the fix, `"Indane LPG Gas Cylinder"` matched `"Bills"` and `"Coca Cola"` returned `"Uncategorized"`, achieving 0 mismatches on all 67 rows.
- **Preventing CSV Corruption on Save:** Writing directly to the main CSV risks losing data if an error interrupts writing. **Solution:** `save_transactions` writes to a `.tmp` file first and swaps it atomically using `os.replace()`.
- **Zero-Income & Empty-Data Crashes:** Computing `savings / income` crashes with `ZeroDivisionError` when a month has only expenses or no rows. **Solution:** Added explicit guards (`if total_income > 0 else 0.0`) and empty-DataFrame checks before plotting or summarizing.

## 7. What I Learned
- Breaking a project into modular files (`tracker`, `categorizer`, `reports`, `main`) makes code much easier to debug, explain, and test.
- Edge-case testing with `pytest` and `tmp_path` catches subtle real-world bugs (like substring false positives and bad CSV headers) early.
- Converting user-facing 1-based row numbers to 0-based Python indices safely requires care when lists are filtered.

## 8. Future Improvements
- Add an optional machine learning classifier so the app learns categories from user edits over time.
- Add spending forecasts for the next month and recurring bill reminders.
- Support importing exported UPI/bank Excel or PDF statements directly.
