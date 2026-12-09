"""Simple local web dashboard for the Personal Finance Tracker using Python's built-in http.server."""

import argparse
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
import os
from urllib.parse import parse_qs, urlparse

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
    load_transactions,
    save_transactions,
)

# Project root paths so the local site works cleanly from any working directory.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "data", "sample_transactions.csv")
BUDGETS_PATH = os.path.join(BASE_DIR, "data", "budgets.json")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")


# Extracts sorted unique YYYY-MM month strings from loaded transactions.
def get_available_months(transactions: list[dict]) -> list[str]:
    """Return a sorted list of unique YYYY-MM months found in transactions."""
    months = {tx["date"][:7] for tx in transactions if len(tx.get("date", "")) >= 7}
    return sorted(months)


# Builds the HTML page string for the local Personal Finance Tracker dashboard.
def render_dashboard_html(
    selected_month: str | None,
    message: str = "",
    error_message: str = "",
) -> str:
    """Load latest CSV/budget data, regenerate PNG charts, and return complete HTML."""
    transactions = load_transactions(CSV_PATH)
    budgets = load_budgets(BUDGETS_PATH)
    months = get_available_months(transactions)

    # Default to the most recent month if none was selected in the URL query.
    if selected_month is None and months:
        selected_month = months[-1]
    elif selected_month == "all":
        selected_month = None

    summary = get_monthly_summary(transactions, month=selected_month)
    categories = get_category_spending(transactions, month=selected_month)
    budget_rows = check_budget_status(transactions, budgets, month=selected_month)
    alerts = get_budget_alerts(budget_rows)

    # Generate updated charts so the browser always displays current data.
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    bar_filename = f"web_category_{selected_month or 'all'}.png"
    trend_filename = "web_monthly_trend.png"
    bar_ok = plot_category_spending(
        transactions, output_path=os.path.join(OUTPUT_DIR, bar_filename), month=selected_month
    )
    trend_ok = plot_monthly_trend(
        transactions, output_path=os.path.join(OUTPUT_DIR, trend_filename)
    )

    month_options = [
        f'<option value="all" {"selected" if selected_month is None else ""}>All Months</option>'
    ]
    for m in months:
        sel = "selected" if m == selected_month else ""
        month_options.append(f'<option value="{escape(m)}" {sel}>{escape(m)}</option>')

    alert_html = ""
    if alerts:
        items = "".join(f"<li>{escape(a)}</li>" for a in alerts)
        alert_html = f'<div class="alert-box"><strong>Budget Alerts:</strong><ul>{items}</ul></div>'

    banner_html = ""
    if message:
        banner_html += f'<div class="notice ok">{escape(message)}</div>'
    if error_message:
        banner_html += f'<div class="notice err">{escape(error_message)}</div>'

    cat_rows_html = "".join(
        f"<tr><td>{escape(c['category'])}</td>"
        f"<td>Rs. {c['spent']:,.2f}</td>"
        f"<td>{c['share_percent']:.2f}%</td></tr>"
        for c in categories
    ) or '<tr><td colspan="3">No expense transactions for this period.</td></tr>'

    budget_rows_html = "".join(
        f"<tr><td>{escape(b['category'])}</td>"
        f"<td>Rs. {b['budget']:,.2f}</td>"
        f"<td>Rs. {b['spent']:,.2f}</td>"
        f"<td>Rs. {b['remaining']:,.2f}</td>"
        f"<td>{b['percent_used']:.1f}%</td>"
        f"<td><span class='badge {('bad' if 'EXCEEDED' in b['status'] else 'warn' if 'WARNING' in b['status'] else 'good')}'>{escape(b['status'])}</span></td></tr>"
        for b in budget_rows
    ) or '<tr><td colspan="6">No budgets configured.</td></tr>'

    # Filter table rows to selected month while preserving 1-based global row numbers for deletion.
    tx_rows_html_list = []
    for idx, tx in enumerate(transactions, start=1):
        if selected_month and not tx["date"].startswith(selected_month):
            continue
        tx_rows_html_list.append(
            f"<tr>"
            f"<td>{idx}</td>"
            f"<td>{escape(tx['date'])}</td>"
            f"<td>{escape(tx['description'])}</td>"
            f"<td>Rs. {tx['amount']:,.2f}</td>"
            f"<td>{escape(tx['category'])}</td>"
            f"<td>{escape(tx['type'])}</td>"
            f"<td><form method='POST' action='/delete' style='margin:0'>"
            f"<input type='hidden' name='row_num' value='{idx}'>"
            f"<input type='hidden' name='month' value='{escape(selected_month or 'all')}'>"
            f"<button type='submit' class='btn-del'>Delete</button></form></td>"
            f"</tr>"
        )
    tx_rows_html = "".join(tx_rows_html_list) or '<tr><td colspan="7">No transactions found.</td></tr>'

    charts_html = ""
    if bar_ok:
        charts_html += f'<div class="chart-card"><img src="/outputs/{escape(bar_filename)}" alt="Category Spending"></div>'
    if trend_ok:
        charts_html += f'<div class="chart-card"><img src="/outputs/{escape(trend_filename)}" alt="Monthly Trend"></div>'

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Personal Finance Tracker</title>
  <style>
    body {{ font-family: Segoe UI, Arial, sans-serif; margin: 0; background: #f4f6f9; color: #1f2937; }}
    .container {{ max-width: 1100px; margin: 24px auto; padding: 0 16px; }}
    .header {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; margin-bottom: 18px; }}
    h1 {{ margin: 0; font-size: 26px; color: #111827; }}
    .cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px; margin-bottom: 18px; }}
    .card {{ background: #fff; padding: 16px; border-radius: 10px; box-shadow: 0 1px 4px rgba(0,0,0,0.08); }}
    .card .label {{ font-size: 13px; color: #6b7280; }}
    .card .val {{ font-size: 22px; font-weight: 700; margin-top: 6px; }}
    .section {{ background: #fff; padding: 18px; border-radius: 10px; box-shadow: 0 1px 4px rgba(0,0,0,0.08); margin-bottom: 18px; }}
    h2 {{ margin-top: 0; font-size: 18px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
    th, td {{ padding: 8px 10px; border-bottom: 1px solid #e5e7eb; text-align: left; }}
    th {{ background: #f9fafb; }}
    .charts {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 14px; }}
    .chart-card img {{ width: 100%; height: auto; border-radius: 6px; }}
    .form-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 10px; align-items: end; }}
    input, select, button {{ padding: 8px 10px; border: 1px solid #d1d5db; border-radius: 6px; font-size: 14px; }}
    button {{ background: #2563eb; color: #fff; border: none; cursor: pointer; font-weight: 600; }}
    button:hover {{ background: #1d4ed8; }}
    .btn-del {{ background: #dc2626; padding: 4px 10px; font-size: 12px; }}
    .btn-del:hover {{ background: #b91c1c; }}
    .alert-box {{ background: #fef3c7; border-left: 4px solid #d97706; padding: 12px 16px; border-radius: 6px; margin-bottom: 18px; }}
    .notice {{ padding: 10px 14px; border-radius: 6px; margin-bottom: 14px; }}
    .notice.ok {{ background: #d1fae5; color: #065f46; }}
    .notice.err {{ background: #fee2e2; color: #991b1b; }}
    .badge {{ padding: 3px 8px; border-radius: 12px; font-size: 12px; font-weight: 600; }}
    .badge.good {{ background: #d1fae5; color: #065f46; }}
    .badge.warn {{ background: #fef3c7; color: #92400e; }}
    .badge.bad {{ background: #fee2e2; color: #991b1b; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>Personal Finance Tracker</h1>
      <form method="GET" action="/" style="display:flex; gap:8px; align-items:center;">
        <label for="month"><strong>Month:</strong></label>
        <select name="month" id="month" onchange="this.form.submit()">
          {''.join(month_options)}
        </select>
      </form>
    </div>

    {banner_html}
    {alert_html}

    <div class="cards">
      <div class="card"><div class="label">Income ({escape(summary['month'])})</div><div class="val">Rs. {summary['income']:,.2f}</div></div>
      <div class="card"><div class="label">Expense</div><div class="val">Rs. {summary['expense']:,.2f}</div></div>
      <div class="card"><div class="label">Savings</div><div class="val">Rs. {summary['savings']:,.2f}</div></div>
      <div class="card"><div class="label">Savings Rate</div><div class="val">{summary['savings_rate']:.2f}%</div></div>
    </div>

    <div class="section">
      <h2>Add Transaction</h2>
      <form method="POST" action="/add" class="form-grid">
        <input type="hidden" name="view_month" value="{escape(selected_month or 'all')}">
        <div><label>Date</label><br><input type="date" name="date" required style="width:100%; box-sizing:border-box;"></div>
        <div><label>Description</label><br><input type="text" name="description" placeholder="e.g. Swiggy Dinner" required style="width:100%; box-sizing:border-box;"></div>
        <div><label>Amount (INR)</label><br><input type="number" step="0.01" min="0.01" name="amount" placeholder="450" required style="width:100%; box-sizing:border-box;"></div>
        <div><label>Category (blank = auto)</label><br><input type="text" name="category" placeholder="Auto-detect" style="width:100%; box-sizing:border-box;"></div>
        <div><label>Type</label><br><select name="type" style="width:100%; box-sizing:border-box;"><option value="expense">Expense</option><option value="income">Income</option></select></div>
        <div><button type="submit" style="width:100%;">Add Transaction</button></div>
      </form>
    </div>

    <div class="section">
      <h2>Charts</h2>
      <div class="charts">{charts_html or '<p>No chart data available yet.</p>'}</div>
    </div>

    <div class="section">
      <h2>Budget vs Actual</h2>
      <table>
        <thead><tr><th>Category</th><th>Budget</th><th>Spent</th><th>Remaining</th><th>Used %</th><th>Status</th></tr></thead>
        <tbody>{budget_rows_html}</tbody>
      </table>
    </div>

    <div class="section">
      <h2>Category-wise Spending</h2>
      <table>
        <thead><tr><th>Category</th><th>Spent</th><th>Share</th></tr></thead>
        <tbody>{cat_rows_html}</tbody>
      </table>
    </div>

    <div class="section">
      <h2>Transactions</h2>
      <table>
        <thead><tr><th>#</th><th>Date</th><th>Description</th><th>Amount</th><th>Category</th><th>Type</th><th>Action</th></tr></thead>
        <tbody>{tx_rows_html}</tbody>
      </table>
    </div>
  </div>
</body>
</html>"""


# Handles browser GET and POST requests for the local finance dashboard.
class FinanceWebHandler(BaseHTTPRequestHandler):
    """Simple HTTP request handler serving the local finance tracker site."""

    # Sends an HTML response with the given status code.
    def _send_html(self, html_text: str, status_code: int = 200) -> None:
        """Send a UTF-8 HTML page response to the browser."""
        body = html_text.encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    # Serves generated PNG chart files from outputs/ safely.
    def _send_chart_image(self, filename: str) -> None:
        """Serve a PNG file from outputs/ while preventing path traversal."""
        safe_name = os.path.basename(filename)
        file_path = os.path.join(OUTPUT_DIR, safe_name)
        if not safe_name.endswith(".png") or not os.path.exists(file_path):
            self.send_error(404, "Chart image not found")
            return

        with open(file_path, mode="rb") as img_file:
            data = img_file.read()
        self.send_response(200)
        self.send_header("Content-Type", "image/png")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    # Handles GET requests for the main dashboard and chart images.
    def do_GET(self) -> None:
        """Serve the dashboard page or generated chart images."""
        parsed = urlparse(self.path)
        if parsed.path.startswith("/outputs/"):
            self._send_chart_image(parsed.path.replace("/outputs/", "", 1))
            return

        query = parse_qs(parsed.query)
        selected_month = query.get("month", [None])[0]
        html_page = render_dashboard_html(selected_month=selected_month)
        self._send_html(html_page)

    # Handles POST requests to add or delete a transaction cleanly.
    def do_POST(self) -> None:
        """Handle form submissions for adding or deleting transactions."""
        length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(length).decode("utf-8", errors="replace")
        form = parse_qs(raw_body)

        if self.path == "/add":
            date_text = form.get("date", [""])[0]
            description = form.get("description", [""])[0]
            amount = form.get("amount", [""])[0]
            category = form.get("category", [""])[0].strip()
            tx_type = form.get("type", ["expense"])[0]
            view_month = form.get("view_month", ["all"])[0]

            if not category:
                category = categorize_transaction(description)

            transactions = load_transactions(CSV_PATH)
            added = add_transaction(transactions, date_text, description, amount, category, tx_type)
            if added is not None and save_transactions(CSV_PATH, transactions):
                msg = f"Added '{added['description']}' under {added['category']}."
                self._send_html(render_dashboard_html(view_month, message=msg))
            else:
                err = "Could not add transaction. Please check date, description, amount (> 0), and type."
                self._send_html(render_dashboard_html(view_month, error_message=err))
            return

        if self.path == "/delete":
            row_text = form.get("row_num", [""])[0]
            view_month = form.get("month", ["all"])[0]
            transactions = load_transactions(CSV_PATH)

            try:
                index = int(row_text) - 1
            except ValueError:
                index = -1

            removed = delete_transaction(transactions, index)
            if removed is not None and save_transactions(CSV_PATH, transactions):
                msg = f"Deleted '{removed['description']}'."
                self._send_html(render_dashboard_html(view_month, message=msg))
            else:
                self._send_html(render_dashboard_html(view_month, error_message="Invalid transaction row."))
            return

        self.send_error(404, "Page not found")


# Starts the local HTTP server on 127.0.0.1 and serves until stopped with Ctrl+C.
def start_server(port: int = 8000) -> None:
    """Start the local web dashboard server on http://127.0.0.1:<port>."""
    server = HTTPServer(("127.0.0.1", port), FinanceWebHandler)
    print(f"Personal Finance Tracker site is running at: http://127.0.0.1:{port}")
    print("Press Ctrl+C in this terminal to stop the server.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run local web dashboard for Personal Finance Tracker.")
    parser.add_argument("--port", type=int, default=8000, help="Port number (default: 8000).")
    args = parser.parse_args()
    start_server(port=args.port)
