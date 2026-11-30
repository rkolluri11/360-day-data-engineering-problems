"""Day 50, problem 3: savepoints - partial rollback.

A savepoint is a bookmark inside a transaction: ROLLBACK TO it
undoes everything after the bookmark and nothing before it. A
batch of adjustments can then survive one bad leg instead of
losing the whole batch - the good legs stay, the bad leg is
dropped, and the transaction still commits as one unit.

This is NOT a nested transaction: there is still exactly one
transaction, one COMMIT, one atomic unit. A savepoint only lets
you rewind part of it.
"""

from __future__ import annotations

import sqlite3

from problem_01_atomic_transfer import balance


def adjust(conn: sqlite3.Connection, account_id: int, delta: int) -> None:
    """One balance adjustment. Raises on a CHECK violation."""
    conn.execute(
        "UPDATE accounts SET balance = balance + ? WHERE account_id = ?",
        (delta, account_id),
    )


def run_batch(
    conn: sqlite3.Connection, steps: list[tuple[int, int]]
) -> list[bool]:
    """Apply each (account_id, delta) in one transaction, with a
    savepoint before every step after the first. A step that
    violates a CHECK is rolled back to its savepoint and skipped;
    the surviving steps commit together.

    Returns one True/False per step, in order.
    """
    results: list[bool] = []
    conn.execute("BEGIN")
    try:
        for i, (account_id, delta) in enumerate(steps):
            conn.execute(f"SAVEPOINT sp_{i}")
            try:
                adjust(conn, account_id, delta)
                conn.execute(f"RELEASE sp_{i}")
                results.append(True)
            except sqlite3.Error:
                conn.execute(f"ROLLBACK TO sp_{i}")
                conn.execute(f"RELEASE sp_{i}")
                results.append(False)
        conn.execute("COMMIT")
    except sqlite3.Error:
        conn.execute("ROLLBACK")
        raise
    return results
