"""Day 50, problem 5: locking - BEGIN IMMEDIATE and the busy timeout.

SQLite has one writer at a time. BEGIN IMMEDIATE takes the write
lock up front, before any statement runs - the safe choice for a
write transaction, because it fails fast instead of failing
halfway through after doing work. A second writer that arrives
while the lock is held gets "database is locked" (after its busy
timeout runs out; with timeout=0, immediately).

The production rules this problem demonstrates: take the lock
early with BEGIN IMMEDIATE, set a busy timeout instead of failing
on the first collision, and retry the whole transaction after
the lock clears - never retry a single statement out of a
half-finished transaction.
"""

from __future__ import annotations

import sqlite3

from problem_01_atomic_transfer import balance


def begin_immediate(conn: sqlite3.Connection) -> None:
    """Take the write lock up front, before any statement runs."""
    conn.execute("BEGIN IMMEDIATE")


def adjust_balance(conn: sqlite3.Connection, account_id: int, delta: int) -> None:
    """One balance adjustment inside the caller's transaction."""
    conn.execute(
        "UPDATE accounts SET balance = balance + ? WHERE account_id = ?",
        (delta, account_id),
    )


def try_write_nowait(path: str, account_id: int, delta: int) -> str | None:
    """Try one write with a zero busy timeout. Returns the error
    message when the database is locked, or None when the write
    went through."""
    conn = sqlite3.connect(path, isolation_level=None, timeout=0)
    try:
        conn.execute(
            "UPDATE accounts SET balance = balance + ? WHERE account_id = ?",
            (delta, account_id),
        )
        return None
    except sqlite3.Error as e:
        return str(e)
    finally:
        conn.close()


def write_with_timeout(
    path: str, account_id: int, delta: int, timeout: float = 5.0
) -> int:
    """One write with a busy timeout: waits for the lock instead of
    failing, then returns the new balance."""
    conn = sqlite3.connect(path, isolation_level=None, timeout=timeout)
    try:
        conn.execute(
            "UPDATE accounts SET balance = balance + ? WHERE account_id = ?",
            (delta, account_id),
        )
        return balance(conn, account_id)
    finally:
        conn.close()
