"""Day 53, problem 1: the second highest salary (LeetCode 176).

The beginner foothold. "Second highest" means sort the salaries,
remove the duplicates, and count down: 13 employees, 12 distinct
salaries, $190,000 down to $75,000. The second highest is
$175,000 - Irene Novak. The query is one line: SELECT DISTINCT
salary ... ORDER BY salary DESC LIMIT 1 OFFSET 1.

The trap is the empty case. With only one salary in the table,
LIMIT 1 OFFSET 1 returns no row at all - but LeetCode wants one
row with NULL. A query that returns nothing and a query that
returns NULL are different answers, and the interviewer is
testing whether you notice. Wrap it in a scalar subquery -
SELECT (SELECT DISTINCT salary ... LIMIT 1 OFFSET 1) - and the
missing second salary comes back as NULL instead of nothing.
"""

from __future__ import annotations

import sqlite3


def second_highest_rows(
    conn: sqlite3.Connection, table: str = "employees"
) -> list[tuple[int]]:
    """The LIMIT/OFFSET form: [(175000,)] on employees, [] when the
    table holds only one distinct salary."""
    rows = conn.execute(
        f"SELECT DISTINCT salary FROM {table} "
        "ORDER BY salary DESC LIMIT 1 OFFSET 1"
    ).fetchall()
    return [tuple(r) for r in rows]


def second_highest_salary(
    conn: sqlite3.Connection, table: str = "employees"
) -> int | None:
    """Second highest salary: 175000 on employees, None when the
    table holds only one distinct salary."""
    rows = second_highest_rows(conn, table)
    return rows[0][0] if rows else None


def second_highest_salary_scalar(
    conn: sqlite3.Connection, table: str = "employees"
) -> int | None:
    """The scalar-subquery form: always one row, NULL when the
    second salary does not exist. 175000 on employees; None on a
    one-salary table - one row with NULL, not zero rows."""
    return conn.execute(
        f"SELECT (SELECT DISTINCT salary FROM {table} "
        "ORDER BY salary DESC LIMIT 1 OFFSET 1)"
    ).fetchone()[0]


def second_highest_earner(conn: sqlite3.Connection) -> tuple[str, int]:
    """Who earns the second highest salary: Irene Novak, $175,000."""
    row = conn.execute(
        "SELECT name, salary FROM employees WHERE salary = "
        "(SELECT DISTINCT salary FROM employees "
        "ORDER BY salary DESC LIMIT 1 OFFSET 1)"
    ).fetchone()
    return (row[0], row[1])
