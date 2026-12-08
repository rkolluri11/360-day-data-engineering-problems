"""Day 53, problem 5: the join trap.

Nina Patel earns $125,000 in Legal - the 5th highest salary in
the company. But departments has no Legal row. INNER JOIN
employees to departments returns 12 rows: Nina is gone, and
Legal vanishes from the top-3 list (10 names, not 11). LEFT JOIN
keeps all 13. The ranking was never wrong; the join was.

Departments also has Operations with no employees at all - the
mirror trap, a dimension row with no facts. And the fix is not
only the join: the portable, pre-window-function way to find
the Nth highest salary is a correlated subquery - count the
distinct salaries above each employee's salary. N=3 gives
$160,000, Karen White, on any database, window functions or not.
Check the join before you trust the ranking.
"""

from __future__ import annotations

import sqlite3


def inner_join_count(conn: sqlite3.Connection) -> int:
    """Employees matched to a department row: 12 - Nina is dropped."""
    return conn.execute(
        "SELECT COUNT(*) FROM employees e "
        "INNER JOIN departments d ON e.department = d.dept_name"
    ).fetchone()[0]


def left_join_count(conn: sqlite3.Connection) -> int:
    """Employees kept by a LEFT JOIN: all 13, Nina included."""
    return conn.execute(
        "SELECT COUNT(*) FROM employees e "
        "LEFT JOIN departments d ON e.department = d.dept_name"
    ).fetchone()[0]


def departments_without_employees(conn: sqlite3.Connection) -> list[str]:
    """Departments with no employees: Operations alone."""
    rows = conn.execute(
        "SELECT d.dept_name FROM departments d "
        "LEFT JOIN employees e ON e.department = d.dept_name "
        "WHERE e.id IS NULL ORDER BY d.dept_name"
    ).fetchall()
    return [r[0] for r in rows]


def top_3_names(conn: sqlite3.Connection, join: str = "LEFT") -> list[str]:
    """Names on the department top-3 list under one join: 11 under
    LEFT JOIN (Nina included), 10 under INNER JOIN (Nina dropped)."""
    if join not in ("LEFT", "INNER"):
        raise ValueError(f"unknown join: {join}")
    rows = conn.execute(
        f"SELECT name FROM (SELECT e.name, DENSE_RANK() OVER "
        "(PARTITION BY e.department ORDER BY e.salary DESC) AS rnk "
        f"FROM employees e {join} JOIN departments d "
        "ON e.department = d.dept_name) "
        "WHERE rnk <= 3 ORDER BY name"
    ).fetchall()
    return [r[0] for r in rows]


def nth_highest_correlated(
    conn: sqlite3.Connection, n: int
) -> tuple[str, int] | None:
    """The portable Nth highest: employees with exactly N-1
    distinct salaries above theirs. N=3 is Karen White, $160,000;
    N=1 Grace Liu, N=2 Irene Novak; N=13 None."""
    row = conn.execute(
        "SELECT name, salary FROM employees e WHERE ? = "
        "(SELECT COUNT(DISTINCT salary) FROM employees "
        "WHERE salary > e.salary)",
        (n - 1,),
    ).fetchone()
    return (row[0], row[1]) if row else None
