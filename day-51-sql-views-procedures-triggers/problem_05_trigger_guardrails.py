"""Day 51, problem 5: trigger guardrails - help vs hurt.

Triggers are right for audit trails and derived data: the log
can never disagree with the table, because the database writes
it itself - no code path can forget. They are wrong for hidden
business logic: a write nobody can see in the code is a write
nobody can debug at 2 AM. If the rule matters, it belongs where
a reader can find it.

And one dialect trap: SQLite keeps recursive triggers OFF by
default (PRAGMA recursive_triggers is 0). A trigger that writes
its own table fires once for the row that set it off, then stops
- the self-log row does not set it off again. That is SQLite's
default, not a guarantee: another database, or the same database
with the pragma flipped on, would recurse. Never rely on a
default you did not set.
"""

from __future__ import annotations

import sqlite3

from problem_04_audit_trigger import (
    audit_count,
    audit_rows,
    create_audit_table,
    create_order_audit_trigger,
)


def recursive_triggers_setting(conn: sqlite3.Connection) -> int:
    """PRAGMA recursive_triggers: 0 (OFF) by default in SQLite."""
    return conn.execute("PRAGMA recursive_triggers").fetchone()[0]


def create_self_log_trigger(conn: sqlite3.Connection) -> None:
    """AFTER INSERT ON order_audit: log the log row itself, once.
    With recursive triggers OFF, the row this trigger inserts does
    NOT fire the trigger again."""
    conn.execute(
        """CREATE TRIGGER trg_audit_self_log AFTER INSERT ON order_audit
        BEGIN
            INSERT INTO order_audit
                (order_id, employee_id, region, amount, order_date, action)
            VALUES (NEW.order_id, NEW.employee_id, NEW.region,
                    NEW.amount, NEW.order_date, 'SELF-LOG');
        END"""
    )
    conn.commit()


def audit_trail_is_inescapable(conn: sqlite3.Connection) -> bool:
    """With the orders trigger in place, every insert is logged -
    even one written as INSERT ... SELECT, a code path that never
    mentions the audit table. True when the audit count matches
    the orders added since the trigger was created."""
    before_orders = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    before_audit = audit_count(conn)
    conn.execute(
        "INSERT INTO orders "
        "SELECT order_id + 100, employee_id, region, amount, order_date "
        "FROM orders WHERE order_id = 1"
    )
    conn.commit()
    after_orders = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    after_audit = audit_count(conn)
    return (after_orders - before_orders) == (after_audit - before_audit) == 1
