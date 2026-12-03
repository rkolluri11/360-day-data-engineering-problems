"""Day 51, problem 4: audit trigger - the log that cannot be forgotten.

An order vanished once and nobody could say who deleted it: no
audit table, no trigger, no trail. The fix is a trigger that
writes the log before anyone can forget to. AFTER INSERT ON
orders, one row into order_audit per inserted row - the trigger
fires once per row, so a two-row INSERT writes two audit rows.

And it fires only for INSERT, exactly as written: an UPDATE and
a DELETE afterwards leave the audit untouched. A trigger does
precisely what its WHEN and its event say - nothing more, and
that precision is the feature.
"""

from __future__ import annotations

import sqlite3


def create_audit_table(conn: sqlite3.Connection) -> None:
    """The audit table: starts empty, filled only by the trigger."""
    conn.execute(
        """CREATE TABLE order_audit (
            audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL, employee_id INTEGER NOT NULL,
            region TEXT NOT NULL, amount INTEGER,
            order_date TEXT NOT NULL, action TEXT NOT NULL)"""
    )
    conn.commit()


def create_order_audit_trigger(conn: sqlite3.Connection) -> None:
    """AFTER INSERT ON orders: log the new row into order_audit."""
    conn.execute(
        """CREATE TRIGGER trg_orders_audit AFTER INSERT ON orders
        BEGIN
            INSERT INTO order_audit
                (order_id, employee_id, region, amount, order_date, action)
            VALUES (NEW.order_id, NEW.employee_id, NEW.region,
                    NEW.amount, NEW.order_date, 'INSERT');
        END"""
    )
    conn.commit()


def audit_count(conn: sqlite3.Connection) -> int:
    """Rows in order_audit: 0 before any insert."""
    return conn.execute("SELECT COUNT(*) FROM order_audit").fetchone()[0]


def audit_rows(conn: sqlite3.Connection) -> list[tuple[int, str]]:
    """Every audit row: (order_id, action), in insertion order."""
    rows = conn.execute(
        "SELECT order_id, action FROM order_audit ORDER BY audit_id"
    ).fetchall()
    return [tuple(r) for r in rows]


def insert_order(
    conn: sqlite3.Connection,
    order_id: int,
    employee_id: int,
    region: str,
    amount: int | None,
    order_date: str,
) -> None:
    """Insert one order into the orders table (fires the trigger)."""
    conn.execute(
        "INSERT INTO orders VALUES (?, ?, ?, ?, ?)",
        (order_id, employee_id, region, amount, order_date),
    )
    conn.commit()


def insert_orders(
    conn: sqlite3.Connection, orders: list[tuple]
) -> None:
    """Insert several orders in ONE statement (the trigger fires
    once per row, not once per statement)."""
    placeholders = ", ".join(["(?, ?, ?, ?, ?)"] * len(orders))
    params = [value for order in orders for value in order]
    conn.execute(f"INSERT INTO orders VALUES {placeholders}", params)
    conn.commit()
