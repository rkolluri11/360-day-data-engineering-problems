"""Day 53, problem 2: Nth highest, any N (LeetCode 177).

Problem 1 with a parameter: SELECT DISTINCT salary ... ORDER BY
salary DESC LIMIT 1 OFFSET N-1. N=1 is the highest ($190,000,
Grace Liu), N=3 is $160,000 (Karen White), N=12 is $75,000 (Leo
Garcia). Only 12 distinct salaries exist, so N=13 returns no
row at all - the honest answer when the Nth salary does not
exist.

The tie trap is the whole lesson. Bob Martinez and Henry Wong
both earn $110,000. The 9th highest: without DISTINCT you get
$110,000, the 9th raw row - the tie counted twice. The right
answer is $105,000 (Mia Brown), the 9th distinct salary. "Nth
highest" counts distinct values, not rows; forget DISTINCT and
every answer past the first tie is wrong.
"""

from __future__ import annotations

import sqlite3


def nth_highest_salary(conn: sqlite3.Connection, n: int) -> int | None:
    """The Nth distinct salary: N=1 190000, N=3 160000, N=9 105000,
    N=12 75000, N=13 None (only 12 distinct salaries exist)."""
    row = conn.execute(
        "SELECT DISTINCT salary FROM employees "
        "ORDER BY salary DESC LIMIT 1 OFFSET ?",
        (n - 1,),
    ).fetchone()
    return row[0] if row else None


def nth_highest_salary_raw(conn: sqlite3.Connection, n: int) -> int | None:
    """The same query WITHOUT DISTINCT - the trap. The 9th raw row
    is $110,000 (the tie counted twice), not the 9th highest
    salary of $105,000."""
    row = conn.execute(
        "SELECT salary FROM employees ORDER BY salary DESC "
        "LIMIT 1 OFFSET ?",
        (n - 1,),
    ).fetchone()
    return row[0] if row else None


def nth_highest_earner(conn: sqlite3.Connection, n: int) -> tuple[str, int] | None:
    """Who earns the Nth highest salary: N=3 is Karen White at
    $160,000; N=13 is None."""
    salary = nth_highest_salary(conn, n)
    if salary is None:
        return None
    row = conn.execute(
        "SELECT name, salary FROM employees WHERE salary = ?",
        (salary,),
    ).fetchone()
    return (row[0], row[1])
