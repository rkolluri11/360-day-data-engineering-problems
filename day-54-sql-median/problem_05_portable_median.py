"""Day 54, problem 5: the portable median - PERCENTILE_CONT and the distinct trap.

The beginner foothold. Postgres and Snowflake have PERCENTILE_CONT
(0.5) - a real median function - but SQLite does not, and the
ROW_NUMBER form from problem 1 is the portable equivalent: number
the sorted rows, keep the middle one (or the average of the two
middle ones). A single percentile helper, parameterised by p,
covers P25, P50, P75 and P90 the same way: nearest rank,
CAST(p*n AS INT)+1. P90 is $175,000 (Irene Novak) - the number a
compensation band would actually be built on.

The trap is DISTINCT. There are 12 distinct salaries, an even
count, and their median is $116,000 - the average of the two
middle distinct values, $112,000 and $120,000. Not $112,000.
Deduping changes the middle: the $110,000 tie (Bob Martinez and
Henry Wong) is one distinct value but two employees, and dropping
the duplicate shifts every row above it up one place. The naive
single-middle-row form on the distinct set returns $112,000 -
the 6th of 12 - and looks exactly like the right answer, which
is why the interviewer asks it. And the self-join definition
from problem 1 returns nothing at all on the distinct set: with
an even count there is no value with equal counts below and
above. A query that returns nothing and a query that returns the
wrong number are both failures, in different directions.
"""

from __future__ import annotations

import sqlite3


def percentile_nearest_rank(
    conn: sqlite3.Connection, p: float, table: str = "employees"
) -> int | None:
    """The portable PERCENTILE_CONT: nearest rank CAST(p*n AS INT)+1.
    p=0.5 -> 112000, p=0.25 -> 105000, p=0.75 -> 145000,
    p=0.9 -> 175000 on employees."""
    row = conn.execute(
        f"SELECT salary FROM (SELECT salary, "
        "ROW_NUMBER() OVER (ORDER BY salary) rn, COUNT(*) OVER () "
        f"n FROM {table}) WHERE rn = CAST(?*n AS INT)+1",
        (p,),
    ).fetchone()
    return row[0] if row else None


def median_distinct_salaries(conn: sqlite3.Connection) -> float:
    """The median of the 12 DISTINCT salaries: 116000.0 - the
    average of the two middle distinct values, $112,000 and
    $120,000. Not $112,000: deduping moves the middle."""
    return conn.execute(
        "SELECT AVG(salary) FROM (SELECT salary, "
        "ROW_NUMBER() OVER (ORDER BY salary) rn, COUNT(*) OVER () "
        "n FROM (SELECT DISTINCT salary FROM employees)) "
        "WHERE rn IN ((n+1)/2, (n+2)/2)"
    ).fetchone()[0]


def median_distinct_salaries_naive(conn: sqlite3.Connection) -> int | None:
    """The naive single-middle-row form on the distinct set:
    112000 - the 6th of 12. It returns the company median by
    coincidence and hides the dedup error completely."""
    row = conn.execute(
        "SELECT salary FROM (SELECT salary, "
        "ROW_NUMBER() OVER (ORDER BY salary) rn, COUNT(*) OVER () "
        "n FROM (SELECT DISTINCT salary FROM employees)) "
        "WHERE rn = (n+1)/2"
    ).fetchone()
    return row[0] if row else None


def self_join_median_distinct(conn: sqlite3.Connection) -> int | None:
    """The self-join definition on the distinct set: None. With
    12 distinct salaries there is no value with equal counts
    below and above - the definition has no answer for an even
    count, and the query returns zero rows instead of a number."""
    row = conn.execute(
        "SELECT e.salary FROM (SELECT DISTINCT salary FROM "
        "employees) e WHERE (SELECT COUNT(*) FROM "
        "(SELECT DISTINCT salary FROM employees) WHERE salary < "
        "e.salary) = (SELECT COUNT(*) FROM "
        "(SELECT DISTINCT salary FROM employees) WHERE salary > "
        "e.salary)"
    ).fetchone()
    return row[0] if row else None


def distinct_middle_two(conn: sqlite3.Connection) -> tuple[int, int]:
    """The two middle distinct salaries: (112000, 120000). Their
    average is the distinct median, $116,000."""
    rows = conn.execute(
        "SELECT salary FROM (SELECT salary, "
        "ROW_NUMBER() OVER (ORDER BY salary) rn, COUNT(*) OVER () "
        "n FROM (SELECT DISTINCT salary FROM employees)) "
        "WHERE rn IN ((n+1)/2, (n+2)/2) ORDER BY rn"
    ).fetchall()
    return (rows[0][0], rows[1][0])
