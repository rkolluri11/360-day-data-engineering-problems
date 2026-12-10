"""Day 54, problem 3: mean vs median - which number is "typical"?

The beginner foothold. The mean salary is $124,615.38 and the
median is $112,000. Both are "the average" in casual speech, and
they disagree by $12,615.38. The mean adds every salary and
divides by 13; the median takes the middle salary. The difference
is one person: Grace Liu earns $190,000, 11.7% of the whole
$1,620,000 payroll, and she pulls the mean up while the median
does not move.

The test is to remove her. Without Grace the mean falls to
$119,166.67 - a $5,448.72 drop from one row out of 13 - while the
median barely moves, to $111,000 (the average of the two middle
salaries, $110,000 and $112,000, because 12 is even). That is the
whole point of the median: it describes the typical employee and
ignores the outlier. A dashboard that reports the mean salary as
"what our engineers earn" is reporting Grace's salary as much as
anyone else's; the median is the number to put in front of a
candidate.
"""

from __future__ import annotations

import sqlite3


def mean_salary(conn: sqlite3.Connection) -> float:
    """The mean salary: 124615.38461538461 on employees - the
    $1,620,000 payroll divided by 13."""
    return conn.execute("SELECT AVG(salary) FROM employees").fetchone()[0]


def mean_vs_median(conn: sqlite3.Connection) -> tuple[float, int, float]:
    """(mean, median, gap): (124615.38..., 112000, 12615.38...).
    The gap is the outlier's footprint in one number."""
    mean = mean_salary(conn)
    median = conn.execute(
        "SELECT salary FROM employees ORDER BY salary "
        "LIMIT 1 OFFSET (SELECT COUNT(*)/2 FROM employees)"
    ).fetchone()[0]
    return (mean, median, mean - median)


def mean_without_top_earner(conn: sqlite3.Connection) -> float:
    """The mean with Grace Liu removed: 119166.66666666667. One
    row out of 13 moves the mean by $5,448.72."""
    return conn.execute(
        "SELECT AVG(salary) FROM employees "
        "WHERE name <> 'Grace Liu'"
    ).fetchone()[0]


def median_without_top_earner(conn: sqlite3.Connection) -> float:
    """The median with Grace Liu removed: 111000.0. Twelve
    salaries is an even count, so the median is the average of
    the two middle salaries, $110,000 and $112,000 - a $1,000
    move, against the mean's $5,448.72."""
    return conn.execute(
        "SELECT AVG(salary) FROM (SELECT salary, "
        "ROW_NUMBER() OVER (ORDER BY salary) rn, COUNT(*) OVER () "
        "n FROM employees WHERE name <> 'Grace Liu') "
        "WHERE rn IN ((n+1)/2, (n+2)/2)"
    ).fetchone()[0]


def top_earner_payroll_share(conn: sqlite3.Connection) -> float:
    """Grace Liu's share of the payroll: 190000 / 1620000 =
    0.11728.... One employee, 11.7% of what the company pays."""
    return conn.execute(
        "SELECT CAST(MAX(salary) AS REAL) / SUM(salary) "
        "FROM employees"
    ).fetchone()[0]
