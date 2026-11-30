"""Day 50, problem 2: payroll - one COMMIT for many legs.

A payroll run credits every employee in a single transaction:
BEGIN, one UPDATE + one log row per payment, COMMIT. Either the
whole run lands or none of it does. If the third payment breaks
a CHECK (an account over its cap), the first two credits - already
executed - roll back with it. Nobody gets paid twice, nobody gets
paid half.

Durability is the other half: once COMMIT returns, the run
survives a crash. Before COMMIT, nothing is durable at all.
"""

from __future__ import annotations

import sqlite3


def run_payroll(
    conn: sqlite3.Connection, payments: list[tuple[int, int]]
) -> bool:
    """Credit every (account_id, amount) in one transaction.

    Returns True on COMMIT, False on ROLLBACK (any leg violated
    a CHECK - the whole run is undone, log rows included).
    """
    try:
        conn.execute("BEGIN")
        for account_id, amount in payments:
            conn.execute(
                "UPDATE accounts SET balance = balance + ? WHERE account_id = ?",
                (amount, account_id),
            )
            conn.execute(
                "INSERT INTO transfer_log (from_account, to_account, amount, status) "
                "VALUES (NULL, ?, ?, 'completed')",
                (account_id, amount),
            )
        conn.execute("COMMIT")
        return True
    except sqlite3.Error:
        conn.execute("ROLLBACK")
        return False


def payroll_log_count(conn: sqlite3.Connection) -> int:
    """Payroll log rows (from_account NULL): 0 in the seed."""
    return conn.execute(
        "SELECT COUNT(*) FROM transfer_log WHERE from_account IS NULL"
    ).fetchone()[0]
