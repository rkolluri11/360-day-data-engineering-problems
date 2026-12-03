"""Day 51, problem 3: packaging the transfer - procedures, honestly.

Day 50's atomic transfer - debit, credit, log row, one
BEGIN...COMMIT - should never be retyped. In Postgres you wrap
it in CREATE PROCEDURE transfer_funds(...) and CALL it by name:
same steps, same result, every caller. That is what a procedure
is: a recipe card.

SQLite has no stored procedures. CREATE PROCEDURE is a syntax
error - there is no procedure to create, and inventing PROCEDURE
syntax would be lying about the dialect. The honest SQLite
equivalent is the same code Day 50 already wrote: one Python
function, transfer_funds, that wraps the whole BEGIN/COMMIT.
The packaging moved up one layer, from the database into the
application - the atomicity did not change. Irene to David
$2,000 commits; the $8,000 overdraft fails the CHECK and rolls
back, exactly as on Day 50.
"""

from __future__ import annotations

import sqlite3


def create_procedure_fails(conn: sqlite3.Connection) -> None:
    """CREATE PROCEDURE in SQLite: a syntax error, every time.
    Raises OperationalError - there is nothing to create."""
    conn.execute(
        "CREATE PROCEDURE transfer_funds(a INT, b INT, c INT) "
        "BEGIN SELECT 1; END"
    )


def balances(conn: sqlite3.Connection) -> dict[int, int]:
    """Every account balance: {1: David, 2: Frank, 3: Irene}."""
    rows = conn.execute(
        "SELECT account_id, balance FROM accounts ORDER BY account_id"
    ).fetchall()
    return {r[0]: r[1] for r in rows}


def total_balance(conn: sqlite3.Connection) -> int:
    """Dollars across all accounts: $16,000, conserved by every
    real transfer."""
    return conn.execute("SELECT SUM(balance) FROM accounts").fetchone()[0]


def log_count(conn: sqlite3.Connection) -> int:
    """Rows in transfer_log: 0 in the seed."""
    return conn.execute("SELECT COUNT(*) FROM transfer_log").fetchone()[0]


def transfer_funds(
    conn: sqlite3.Connection, from_id: int, to_id: int, amount: int
) -> bool:
    """The transfer as one callable unit - the procedure SQLite
    cannot store, written where SQLite can run it.

    One BEGIN...COMMIT around debit, credit and log row. Returns
    True on COMMIT, False on ROLLBACK (a leg violated a CHECK).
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
