"""Day 50, problem 4: isolation levels - what other transactions see.

SQLite has two isolation levels, and this problem shows both:

1. SERIALIZABLE (the default) - snapshot stability. A reader
   inside one read transaction sees the same value on every read,
   even while another connection commits a change in between. The
   new value appears only after the reader's own transaction ends.
   (Needs WAL mode: in rollback-journal mode a long read
   transaction blocks the writer's commit, so the writer could
   never land its change while the reader was still looking.)
2. READ UNCOMMITTED - the dirty read. On a shared-cache database,
   a second connection normally cannot even read a table another
   connection is writing - it raises "database table is locked".
   With PRAGMA read_uncommitted = ON it reads straight through
   and sees the uncommitted value. If the writer then rolls back,
   the dirty reader has seen a value that never existed.

The lesson: the default keeps you safe by default, and opting
out of it means reading data that may be rolled back a second
later.
"""

from __future__ import annotations

import sqlite3

from seed import create_company_db

SHARED_URI_TEMPLATE = "file:{name}?mode=memory&cache=shared"


def read_balance(conn: sqlite3.Connection, account_id: int) -> int:
    """One account's balance as this connection sees it."""
    return conn.execute(
        "SELECT balance FROM accounts WHERE account_id = ?", (account_id,)
    ).fetchone()[0]


def open_wal_db(path: str) -> sqlite3.Connection:
    """Open a file database in WAL mode (readers never block writers),
    seeded if the file is fresh."""
    import os

    fresh = not os.path.exists(path) or os.path.getsize(path) == 0
    conn = sqlite3.connect(path, isolation_level=None)
    if fresh:
        conn.close()
        conn = create_company_db(path)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def open_shared_seed(name: str) -> sqlite3.Connection:
    """Build the seeded database in a named shared-cache memory
    database and return the holder connection. It MUST stay open
    while the other connections use the database, or the database
    vanishes.
    """
    return create_company_db(SHARED_URI_TEMPLATE.format(name=name))


def open_shared_connection(
    name: str, read_uncommitted: bool = False
) -> sqlite3.Connection:
    """Another connection to the same named shared-cache database."""
    conn = sqlite3.connect(
        SHARED_URI_TEMPLATE.format(name=name), uri=True, isolation_level=None
    )
    if read_uncommitted:
        conn.execute("PRAGMA read_uncommitted = ON")
    return conn


def begin_uncommitted_write(
    conn: sqlite3.Connection, account_id: int, new_balance: int
) -> None:
    """BEGIN, then update the balance - and stop there, without
    COMMIT. The change is visible only as the isolation level
    allows until this connection commits or rolls back.
    """
    conn.execute("BEGIN")
    conn.execute(
        "UPDATE accounts SET balance = ? WHERE account_id = ?",
        (new_balance, account_id),
    )
