"""Day 50, problem 1: atomic transfer - BEGIN / COMMIT / ROLLBACK.

The beginner foothold. A transfer is two writes that must land
together: debit one account, credit the other, write the log row.
Wrap all three in BEGIN ... COMMIT and they are atomic - either
all three are durable or none of them happened. If any leg fails
(a CHECK violation: an overdraft, or a credit past the cap),
ROLLBACK undoes the legs that already ran.

The contrast is the naive version: same three statements, no
transaction, on an autocommit connection. The debit commits the
instant it runs; when the credit then fails, the money is simply
gone. That is not a theoretical risk - it is how money vanishes
in production when a driver defaults to autocommit and nobody
wraps the transfer.
"""

from __future__ import annotations

import sqlite3


def balances(conn: sqlite3.Connection) -> dict[int, int]:
    """Every account balance: {1: David, 2: Frank, 3: Irene}."""
    rows = conn.execute(
        "SELECT account_id, balance FROM accounts ORDER BY account_id"
    ).fetchall()
    return {r[0]: r[1] for r in rows}


def balance(conn: sqlite3.Connection, account_id: int) -> int:
    """One account's balance."""
    return conn.execute(
        "SELECT balance FROM accounts WHERE account_id = ?", (account_id,)
    ).fetchone()[0]


def total_balance(conn: sqlite3.Connection) -> int:
    """Dollars across all accounts: $16,000 in the seed, and every
    real transfer must conserve it."""
    return conn.execute("SELECT SUM(balance) FROM accounts").fetchone()[0]


def log_count(conn: sqlite3.Connection) -> int:
    """Rows in transfer_log: 0 in the seed."""
    return conn.execute("SELECT COUNT(*) FROM transfer_log").fetchone()[0]


def transfer(
    conn: sqlite3.Connection, from_id: int, to_id: int, amount: int
) -> bool:
    """Move `amount` from one account to another, atomically.

    Returns True on COMMIT, False on ROLLBACK (a leg violated a
    CHECK). The log row is written inside the same transaction, so
    the log and the balances can never disagree.
    """
    try:
        conn.execute("BEGIN")
        conn.execute(
            "UPDATE accounts SET balance = balance - ? WHERE account_id = ?",
            (amount, from_id),
        )
        conn.execute(
            "UPDATE accounts SET balance = balance + ? WHERE account_id = ?",
            (amount, to_id),
        )
        conn.execute(
            "INSERT INTO transfer_log (from_account, to_account, amount, status) "
            "VALUES (?, ?, ?, 'completed')",
            (from_id, to_id, amount),
        )
        conn.execute("COMMIT")
        return True
    except sqlite3.Error:
        conn.execute("ROLLBACK")
        return False


def transfer_naive(
    conn: sqlite3.Connection, from_id: int, to_id: int, amount: int
) -> None:
    """The same three statements with NO transaction, on an
    autocommit connection. Each statement commits on its own, so
    when the credit fails, the debit has already stuck - and the
    money is gone. Raises the CHECK violation to the caller.
    """
    conn.execute(
        "UPDATE accounts SET balance = balance - ? WHERE account_id = ?",
        (amount, from_id),
    )
    conn.execute(
        "UPDATE accounts SET balance = balance + ? WHERE account_id = ?",
        (amount, to_id),
    )
    conn.execute(
        "INSERT INTO transfer_log (from_account, to_account, amount, status) "
        "VALUES (?, ?, ?, 'completed')",
        (from_id, to_id, amount),
    )
