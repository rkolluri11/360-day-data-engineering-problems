"""Day 53, problem 3: top 3 per department.

The window-function day. DENSE_RANK() OVER (PARTITION BY
department ORDER BY salary DESC) ranks each employee inside
their own department, then keep rank <= 3. Eleven rows:
Engineering Grace, Alice, Carol; Sales Irene, Frank, David;
Data Karen, Jack; HR Mia, Leo; Legal Nina alone.

Two details matter. First, PARTITION BY restarts the ranking
per department - without it you get the company top 3, not the
department top 3. Second, DENSE_RANK (not RANK, not ROW_NUMBER)
is the function that keeps ties together: if two people tied
for 3rd, both stay in. Legal has only Nina, so it contributes
one row - and that is exactly the row problem 5 shows an INNER
JOIN would lose.
"""

from __future__ import annotations

import sqlite3


def top_n_per_department(
    conn: sqlite3.Connection, n: int = 3
) -> list[tuple[str, str, int, int]]:
    """Top-N earners per department by DENSE_RANK: 11 rows at N=3,
    9 rows at N=2. Ordered by department, then rank."""
    rows = conn.execute(
        "SELECT name, department, salary, rnk FROM ("
        "SELECT name, department, salary, "
        "DENSE_RANK() OVER (PARTITION BY department "
        "ORDER BY salary DESC) AS rnk FROM employees) "
        "WHERE rnk <= ? ORDER BY department, rnk, name",
        (n,),
    ).fetchall()
    return [tuple(r) for r in rows]


def top_3_per_department(conn: sqlite3.Connection) -> list[tuple[str, str, int, int]]:
    """The 11-row top-3 list: Engineering 3, Sales 3, Data 2,
    HR 2, Legal 1."""
    return top_n_per_department(conn, 3)
