"""Day 54, problem 2: the median per department - the even-count trap.

The beginner foothold. A median per group is the same middle-row
idea with PARTITION BY: number the salaries inside each department,
keep the middle row. Engineering has 5 salaries, so the 3rd -
$112,000. Sales has 3, so the 2nd - $98,000. Legal has 1, so its
only salary - $125,000.

The trap is the even count. Data has 2 salaries ($120,000 and
$160,000) and HR has 2 ($75,000 and $105,000): there is no middle
row, so the median is the average of the two middle rows -
$140,000 for Data, $90,000 for HR. The naive query keeps one
middle row, (n+1)/2, and silently returns the lower of the two:
$120,000 for Data, $75,000 for HR. It is wrong by $20,000 and
$15,000, and nothing in the result says so. The correct form
keeps both middle rows - rn IN ((n+1)/2, (n+2)/2) - and averages
them; for odd counts the two expressions pick the same row twice,
so one form covers both cases.
"""

from __future__ import annotations

import sqlite3


def median_by_department(conn: sqlite3.Connection) -> dict[str, float]:
    """The median salary per department, even counts averaged:
    Data 140000.0, Engineering 112000.0, HR 90000.0, Legal
    125000.0, Sales 98000.0. Keep both middle rows and average
    them - for odd counts the two middle-row expressions are the
    same row, so the average is that row."""
    rows = conn.execute(
        "SELECT department, AVG(salary) FROM (SELECT department, "
        "salary, ROW_NUMBER() OVER (PARTITION BY department "
        "ORDER BY salary) rn, COUNT(*) OVER (PARTITION BY "
        "department) n FROM employees) "
        "WHERE rn IN ((n+1)/2, (n+2)/2) GROUP BY department "
        "ORDER BY department"
    ).fetchall()
    return {dept: median for dept, median in rows}


def median_by_department_naive(conn: sqlite3.Connection) -> dict[str, int]:
    """The naive single-middle-row form: Data 120000, HR 75000 -
    wrong for the two even-count departments, right for the odd
    ones (Engineering 112000, Legal 125000, Sales 98000). The
    query runs clean and returns a number for every department;
    the error is silent, which is exactly why it ships to
    production."""
    rows = conn.execute(
        "SELECT department, salary FROM (SELECT department, "
        "salary, ROW_NUMBER() OVER (PARTITION BY department "
        "ORDER BY salary) rn, COUNT(*) OVER (PARTITION BY "
        "department) n FROM employees) WHERE rn = (n+1)/2 "
        "ORDER BY department"
    ).fetchall()
    return {dept: salary for dept, salary in rows}


def even_count_departments(conn: sqlite3.Connection) -> list[str]:
    """Departments where the median needs the two-middle-rows
    average: ['Data', 'HR']. These are the departments the naive
    query gets wrong - and the only way to know is to count first."""
    rows = conn.execute(
        "SELECT department FROM employees GROUP BY department "
        "HAVING COUNT(*) % 2 = 0 ORDER BY department"
    ).fetchall()
    return [row[0] for row in rows]
