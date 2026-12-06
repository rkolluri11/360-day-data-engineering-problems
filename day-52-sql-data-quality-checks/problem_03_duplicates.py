"""Day 52, problem 3: duplicates - same check, two answers.

crm_contacts holds 8 rows but only 4 distinct emails: David Kim
3 times, Frank Lopez twice, Irene Novak twice, Grace Liu once.
Half the table is a repeat - the same person imported from the
web, from an import file, and from a referral, each time as a
new row. COUNT(*) says 8; COUNT(DISTINCT email) says 4. The
gap between them is the duplicate count.

Run the same check on orders: GROUP BY order_id HAVING
COUNT(*) > 1 returns nothing - 0 duplicate order_ids. Same
check, two answers, and that is the point: a duplicate check
does not decide anything on its own. In the CRM the repeats are
a mess to clean up; in orders a duplicate id would be a broken
key. The check flags it; a human decides whether to keep it.
"""

from __future__ import annotations

import sqlite3


def crm_duplicate_summary(conn: sqlite3.Connection) -> dict[str, int]:
    """CRM rows, distinct emails, and the duplicate-row gap: 8, 4, 4."""
    rows = conn.execute("SELECT COUNT(*) FROM crm_contacts").fetchone()[0]
    distinct = conn.execute(
        "SELECT COUNT(DISTINCT email) FROM crm_contacts"
    ).fetchone()[0]
    return {"rows": rows, "distinct_emails": distinct, "duplicate_rows": rows - distinct}


def email_counts(conn: sqlite3.Connection) -> list[tuple[str, int]]:
    """Rows per email, most repeated first.

    David 3, Irene 2, Frank 2, Grace 1.
    """
    rows = conn.execute(
        "SELECT email, COUNT(*) FROM crm_contacts "
        "GROUP BY email ORDER BY COUNT(*) DESC, email"
    ).fetchall()
    return [tuple(r) for r in rows]


def duplicate_order_ids(conn: sqlite3.Connection) -> list[int]:
    """order_ids appearing more than once: none - the key is clean."""
    rows = conn.execute(
        "SELECT order_id FROM orders GROUP BY order_id HAVING COUNT(*) > 1"
    ).fetchall()
    return [r[0] for r in rows]


def check_order_ids_unique(conn: sqlite3.Connection) -> str:
    """PASS: 0 duplicate order_ids."""
    return "PASS" if not duplicate_order_ids(conn) else "FAIL"


def check_crm_emails_unique(conn: sqlite3.Connection) -> str:
    """FAIL: 8 rows, 4 distinct emails - half the table repeats."""
    summary = crm_duplicate_summary(conn)
    return "PASS" if summary["duplicate_rows"] == 0 else "FAIL"
