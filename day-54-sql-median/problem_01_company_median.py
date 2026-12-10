"""Day 54, problem 1: the company median - the middle salary.

The beginner foothold. The median is the value in the middle when
you sort: 13 employees, so the 7th salary, $112,000 - Carol Davis,
with 6 salaries below and 6 above. There is no MEDIAN() in SQLite,
so the median is a query you build: sort, count, and take the
middle row with LIMIT 1 OFFSET n/2, or number the rows with
ROW_NUMBER() and keep row (n+1)/2.

The definition is the portable one, and it is worth stating
exactly: the median is the value with as many salaries below it
as above it. That is a self-join - count the salaries below each
salary, count the ones above, keep the row where the counts are
equal. All three forms agree at $112,000, and the self-join form
is the one that survives a move to any database.
"""

from __future__ import annotations

import sqlite3


def median_salary_offset(conn: sqlite3.Connection) -> int | None:
    """The LIMIT/OFFSET form: 112000 on employees. Sort the salaries,
    skip n/2 rows, take one. Integer division: 13/2 is 6 in SQLite."""
    return conn.execute(
        "SELECT salary FROM employees ORDER BY salary "
        "LIMIT 1 OFFSET (SELECT COUNT(*)/2 FROM employees)"
    ).fetchone()[0]


def median_salary_row_number(conn: sqlite3.Connection) -> int | None:
    """The ROW_NUMBER form: 112000 on employees. Number the sorted
    salaries 1..13 and keep row (n+1)/2 - the 7th. This is the form
    that generalises to the per-department median in problem 2."""
    row = conn.execute(
        "SELECT salary FROM (SELECT salary, "
        "ROW_NUMBER() OVER (ORDER BY salary) rn, COUNT(*) OVER () n "
        "FROM employees) WHERE rn = (n+1)/2"
    ).fetchone()
    return row[0] if row else None


def median_salary_self_join(conn: sqlite3.Connection) -> int | None:
    """The definition form: 112000 on employees. The median is the
    salary with as many salaries below it as above it - 6 and 6.
    No window function, no LIMIT: it runs on any database, and it
    is the form that exposes the even-count problem in problem 5,
    where no row satisfies it at all."""
    row = conn.execute(
        "SELECT e.salary FROM employees e WHERE "
        "(SELECT COUNT(*) FROM employees WHERE salary < e.salary) = "
        "(SELECT COUNT(*) FROM employees WHERE salary > e.salary)"
    ).fetchone()
    return row[0] if row else None


def median_earner(conn: sqlite3.Connection) -> tuple[str, int]:
    """Who earns the median salary: Carol Davis, $112,000 - the
    Data Engineer in the middle of the pay scale."""
    row = conn.execute(
        "SELECT name, salary FROM employees WHERE salary = "
        "(SELECT salary FROM employees ORDER BY salary "
        "LIMIT 1 OFFSET (SELECT COUNT(*)/2 FROM employees))"
    ).fetchone()
    return (row[0], row[1])


def count_below_above_median(conn: sqlite3.Connection) -> tuple[int, int, int]:
    """How many salaries sit below, at, and above the median:
    (6, 1, 6). The median is a single employee's salary here -
    no tie at the middle, so the middle is unambiguous."""
    below, at, above = conn.execute(
        "SELECT "
        "(SELECT COUNT(*) FROM employees WHERE salary < 112000), "
        "(SELECT COUNT(*) FROM employees WHERE salary = 112000), "
        "(SELECT COUNT(*) FROM employees WHERE salary > 112000)"
    ).fetchone()
    return (below, at, above)
