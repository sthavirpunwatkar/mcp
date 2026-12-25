from typing import Literal

from fastmcp import FastMCP
import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(__file__), "expenses.db")
CATEGORIES_PATH = os.path.join(os.path.dirname(__file__), "categories.json")

Currency = Literal[
    "USD", "EUR", "GBP", "INR", "JPY", "AUD", "CAD", "CHF", "CNY",
    "KRW", "BRL", "MXN", "SGD", "NZD", "ZAR",
]

mcp = FastMCP("ExpenseTracker")

def init_db():
    with sqlite3.connect(DB_PATH) as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS expenses(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                amount REAL NOT NULL,
                currency TEXT NOT NULL DEFAULT 'USD',
                category TEXT NOT NULL,
                subcategory TEXT DEFAULT '',
                note TEXT DEFAULT ''
            )
        """)

        columns = {row[1] for row in c.execute("PRAGMA table_info(expenses)")}
        if "currency" not in columns:
            c.execute("ALTER TABLE expenses ADD COLUMN currency TEXT NOT NULL DEFAULT 'USD'")

init_db()

@mcp.tool()
def add_expense(date: str, amount: float, currency: Currency, category: str, subcategory: str = "", note: str = ""):
    '''Add a new expense entry with an explicit ISO 4217-style currency code.'''
    with sqlite3.connect(DB_PATH) as c:
        cur = c.execute(
            "INSERT INTO expenses(date, amount, currency, category, subcategory, note) VALUES (?,?,?,?,?,?)",
            (date, amount, currency, category, subcategory, note)
        )
        return {"status": "ok", "id": cur.lastrowid, "currency": currency}

@mcp.tool()
def update_expense(
    expense_id: int,
    date: str | None = None,
    amount: float | None = None,
    currency: Currency | None = None,
    category: str | None = None,
    subcategory: str | None = None,
    note: str | None = None,
):
    '''Update one or more fields for an expense identified by expense_id.'''
    updates = {
        "date": date,
        "amount": amount,
        "currency": currency,
        "category": category,
        "subcategory": subcategory,
        "note": note,
    }
    updates = {key: value for key, value in updates.items() if value is not None}

    if not updates:
        return {"status": "error", "message": "No fields provided for update"}

    set_clause = ", ".join(f"{key} = ?" for key in updates)
    values = list(updates.values())

    with sqlite3.connect(DB_PATH) as c:
        cur = c.execute(
            f"UPDATE expenses SET {set_clause} WHERE id = ?",
            (*values, expense_id),
        )
        if cur.rowcount == 0:
            return {"status": "error", "message": f"Expense {expense_id} not found"}

        row = c.execute(
            "SELECT id, date, amount, currency, category, subcategory, note FROM expenses WHERE id = ?",
            (expense_id,),
        ).fetchone()

    columns = ["id", "date", "amount", "currency", "category", "subcategory", "note"]
    return {"status": "ok", **dict(zip(columns, row))}

@mcp.tool()
def delete_expense(expense_id: int):
    '''Delete an expense identified by expense_id.'''
    with sqlite3.connect(DB_PATH) as c:
        cur = c.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
        if cur.rowcount == 0:
            return {"status": "error", "message": f"Expense {expense_id} not found"}

    return {"status": "ok", "deleted_id": expense_id}

@mcp.tool()
def list_expenses(start_date: str, end_date: str, currency: Currency | None = None):
    '''List expense entries within an inclusive date range, optionally filtered by currency.'''
    with sqlite3.connect(DB_PATH) as c:
        query = """
            SELECT id, date, amount, currency, category, subcategory, note
            FROM expenses
            WHERE date BETWEEN ? AND ?
        """
        params = [start_date, end_date]

        if currency:
            query += " AND currency = ?"
            params.append(currency)

        query += " ORDER BY id ASC"
        cur = c.execute(query, params)
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]

@mcp.tool()
def summarize(start_date: str, end_date: str, category: str | None = None, currency: Currency | None = None):
    '''Summarize expenses by category and currency within an inclusive date range.'''
    with sqlite3.connect(DB_PATH) as c:
        query = (
            """
            SELECT category, currency, SUM(amount) AS total_amount
            FROM expenses
            WHERE date BETWEEN ? AND ?
            """
        )
        params = [start_date, end_date]

        if category:
            query += " AND category = ?"
            params.append(category)

        if currency:
            query += " AND currency = ?"
            params.append(currency)

        query += " GROUP BY category, currency ORDER BY category ASC, currency ASC"

        cur = c.execute(query, params)
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]

@mcp.resource("expense://categories", mime_type="application/json")
def categories():
    # Read fresh each time so you can edit the file without restarting
    with open(CATEGORIES_PATH, "r", encoding="utf-8") as f:
        return f.read()

if __name__ == "__main__":
    mcp.run()