"""Day 53, problem 4: ROW_NUMBER vs RANK vs DENSE_RANK.

Same table, three answers. Bob Martinez and Henry Wong both
earn $110,000 in Engineering. ROW_NUMBER splits the tie - one
gets 4th, the other 5th - and which is which is arbitrary: the
function promises unique numbers, not a fair order. RANK and
DENSE_RANK both give them 4th, because ties belong together.

The difference shows up in the next number and in the count.
Top 4 in Engineering: ROW_NUMBER keeps 4 names, DENSE_RANK
keeps 5 (both tied 4th-place rows are in). Company-wide, RANK
and DENSE_RANK diverge after the tie: Mia Brown, at $105,000,
is RANK 10 (the tie consumed ranks 8 and 9) but DENSE_RANK 9
(the tie consumed only rank 8). The query is easy; naming the
rule is the interview.
"""

from __future__ import annotations

import sqlite3

_RANK_FUNCTIONS = {"ROW_NUMBER", "RANK", "DENSE_RANK"}


def engineering_rankings(
    conn: sqlite3.Connection,
) -> list[tuple[str, int, int, int, int]]:
    """Engineering ranked three ways: (name, salary, row_number,
    rank, dense_rank), highest salary first. Grace 1/1/1, Alice
    2/2/2, Carol 3/3/3, then Bob and Henry share rank 4 under
    RANK and DENSE_RANK while ROW_NUMBER splits them 4 and 5."""
    rows = conn.execute(
        "SELECT name, salary, "
        "ROW_NUMBER() OVER (ORDER BY salary DESC) AS rn, "
        "RANK() OVER (ORDER BY salary DESC) AS rk, "
        "DENSE_RANK() OVER (ORDER BY salary DESC) AS dr "
        "FROM employees WHERE department = 'Engineering' "
        "ORDER BY salary DESC"
    ).fetchall()
    return [tuple(r) for r in rows]


def top_n_count(
    conn: sqlite3.Connection,
    func: str,
    n: int,
    department: str = "Engineering",
) -> int:
    """How many names a top-N keeps under one ranking function.
    Top 4 in Engineering: ROW_NUMBER 4, DENSE_RANK 5."""
    if func not in _RANK_FUNCTIONS:
        raise ValueError(f"unknown ranking function: {func}")
    return conn.execute(
        f"SELECT COUNT(*) FROM (SELECT {func}() OVER "
        "(ORDER BY salary DESC) AS r FROM employees "
        "WHERE department = ?) WHERE r <= ?",
        (department, n),
    ).fetchone()[0]


def company_rank(conn: sqlite3.Connection, name: str) -> tuple[int, int]:
    """(RANK, DENSE_RANK) company-wide for one employee. Mia Brown
    is (10, 9) - the tie consumed an extra rank under RANK.
    Nina Patel is (5, 5)."""
    row = conn.execute(
        "SELECT rk, dr FROM (SELECT name, "
        "RANK() OVER (ORDER BY salary DESC) AS rk, "
        "DENSE_RANK() OVER (ORDER BY salary DESC) AS dr "
        "FROM employees) WHERE name = ?",
        (name,),
    ).fetchone()
    return (row[0], row[1])
