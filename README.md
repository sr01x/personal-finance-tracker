# Personal Finance Tracker (CLI)

A beginner-friendly Python command-line application that tracks personal income and expenses in CSV format, automatically suggests spending categories, checks monthly budgets, and generates visual charts.

## Features

- **Manage Transactions (CRUD):** Load, add, list, edit, delete, and safely save transactions in CSV format using atomic file replacement (`os.replace`).
- **Input Validation:** Validates dates (`YYYY-MM-DD`), positive amounts, transaction types (`income`/`expense`), month filters (`YYYY-MM`), and menu choices with friendly error messages.
- **Auto-Categorizer:** Suggests categories from transaction descriptions (e.g., `Swiggy` -> `Food`, `Uber` -> `Transport`, `BESCOM` -> `Bills`) using whole-word regex matching, falling back to `Uncategorized`.
- **Monthly Reports & Budget Alerts:** Computes monthly income, expenses, savings, and savings rate (%) with `pandas`, plus budget vs. actual alerts at **80% (WARNING)** and **100% (EXCEEDED)** from `data/budgets.json`.
- **Charts & Export:** Exports formatted text reports and saves two PNG charts (`category_spending_*.png` bar chart and `monthly_trend.png` line chart) into `outputs/`.
- **Clean CLI Tables:** Uses `tabulate` for readable tables with 1-based row numbers.

## Folder Structure

```text
personal-finance-tracker/
├── data/
│   ├── sample_transactions.csv   # 67 sample Indian transactions across 3 months
│   └── budgets.json              # Monthly category budget limits (INR)
├── outputs/                      # Saved text reports and PNG charts
├── src/
│   ├── __init__.py
│   ├── tracker.py                # CSV loading, validation, CRUD, and safe save
│   ├── categorizer.py            # Whole-word keyword category detection
│   └── reports.py                # Monthly summaries, budget alerts, matplotlib PNGs
├── tests/
│   ├── test_tracker.py           # Tests for CSV loading, CRUD, and bad/empty inputs
│   ├── test_categorizer.py       # Tests for keyword rules and whole-word matching
│   └── test_reports.py           # Tests for math, zero income, alerts, and charts
├── main.py                       # Interactive CLI menu and argparse entry point
├── requirements.txt              # External Python dependencies
├── README.md                     # Setup and usage guide
├── WRITEUP.md                    # 1-page project summary and challenges
└── .gitignore
```

## Step-by-Step Setup on Windows

Open **PowerShell** inside the project folder (`personal-finance-tracker`) and run these commands one by one:

1. **Create a virtual environment:**
   ```powershell
   python -m venv venv
   ```

2. **Activate the virtual environment:**
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```
   *(If PowerShell shows an execution policy error, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and retry. In Command Prompt `cmd.exe`, run `venv\Scripts\activate.bat` instead.)*

3. **Install required packages:**
   ```powershell
   pip install -r requirements.txt
   ```

## Copy-Paste Commands to Run the App & Tests

- **Start the interactive CLI app (uses `data/sample_transactions.csv` by default):**
  ```powershell
  python main.py
  ```

- **Run with a custom CSV file:**
  ```powershell
  python main.py --file data/sample_transactions.csv
  ```

- **Print a monthly report directly without opening the menu:**
  ```powershell
  python main.py --file data/sample_transactions.csv --month 2026-11
  ```

- **Run all automated tests:**
  ```powershell
  pytest -v
  ```

## Usage Examples

### Interactive Menu Flow
1. Run `python main.py`.
2. Choose `1` to add a transaction—leave the category blank and press Enter to accept the auto-suggested category (for example, `"Swiggy"` suggests `'Food'`).
3. Choose `2` to view transactions in a table (optionally filter by `YYYY-MM` or `income`/`expense`).
4. Choose `3` or `4` and enter the `#` row number shown in the table to edit or delete (delete asks for `yes/no` confirmation).
5. Choose `5` for a monthly summary, `6` for budget alerts, or `7` to export a `.txt` report and PNG charts to `outputs/`.

### Sample CLI Output (`python main.py --file data/sample_transactions.csv --month 2026-11`)

```text
=== Monthly Report (2026-11) ===
+----------+---------------+---------------+---------------+----------------+
| Period   | Income        | Expense       | Savings       | Savings Rate   |
+==========+===============+===============+===============+================+
| 2026-11  | Rs. 61,280.00 | Rs. 30,984.00 | Rs. 30,296.00 | 49.44%         |
+----------+---------------+---------------+---------------+----------------+

--- Category-wise Spending ---
+---------------+---------------+---------+
| Category      | Spent         | Share   |
+===============+===============+=========+
| Rent          | Rs. 14,000.00 | 45.18%  |
+---------------+---------------+---------+
| Food          | Rs. 4,475.00  | 14.44%  |
+---------------+---------------+---------+
| Bills         | Rs. 3,008.00  | 9.71%   |
+---------------+---------------+---------+
| UPI Transfer  | Rs. 3,000.00  | 9.68%   |
+---------------+---------------+---------+
| Shopping      | Rs. 2,649.00  | 8.55%   |
+---------------+---------------+---------+
| Health        | Rs. 1,499.00  | 4.84%   |
+---------------+---------------+---------+
| Entertainment | Rs. 1,448.00  | 4.67%   |
+---------------+---------------+---------+
| Transport     | Rs. 905.00    | 2.92%   |
+---------------+---------------+---------+

--- Budget Alerts ---
* ALERT [100%+]: 'Rent' spent Rs. 14000.00 / Rs. 14000.00 (100.0%)
* WARNING [80%+]: 'Bills' spent Rs. 3008.00 / Rs. 3500.00 (85.9%)
* WARNING [80%+]: 'Entertainment' spent Rs. 1448.00 / Rs. 1500.00 (96.5%)
```

## Chart Screenshots (Placeholder)

Exporting a report (menu option `7`) saves PNG charts into the `outputs/` folder. After running an export, your screenshots will appear at:

- **Category Spending Bar Chart:** `outputs/category_spending_2026-11.png` *(or `outputs/category_spending.png`)*
  <!-- ![Category Spending Bar Chart](outputs/category_spending_2026-11.png) -->
- **Monthly Income vs. Expense Trend:** `outputs/monthly_trend.png`
  <!-- ![Monthly Trend Line Chart](outputs/monthly_trend.png) -->

*(Uncomment the Markdown image lines above once you generate charts in `outputs/` and want to embed them here.)*

## Limitations

- The keyword categorizer only recognizes keywords listed in `CATEGORY_KEYWORDS`; unfamiliar merchants fall back to `Uncategorized`.
- Stores data locally in a single CSV file with no user login, password protection, or multi-user database support.
- Assumes all amounts are in a single currency (`INR`) and relies on manual entry or pre-formatted CSV files.

## Future Ideas

- Train a small machine learning / NLP classifier (for example with `scikit-learn`) to categorize unseen merchant names automatically.
- Forecast next month's expected expenses based on past 3–6 month spending trends.
- Import bank or UPI statements directly from downloaded PDF/Excel files.
- Add recurring transaction reminders (rent, OTT subscriptions, mobile bills) and a simple web dashboard.

---

Built as a learning project with the help of an AI coding assistant. I reviewed, tested and understood each part.
