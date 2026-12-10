"""Day 54, problem 4: quartiles, the IQR, and the NULL in the middle.

The beginner foothold. The median is the 50th percentile; the
same middle-row idea gives the 25th and 75th. Nearest-rank on 13
salaries: P25 is the 4th salary, $105,000 (Mia Brown), P75 is the
10th, $145,000 (Alice Chen), so the interquartile range - the
spread of the middle half of the company - is $40,000. NTILE(4)
splits the same 13 rows into four buckets, 4/3/3/3: Q1 $75,000-
$105,000, Q2 $110,000-$112,000, Q3 $120,000-$145,000, Q4
$160,000-$190,000. Note the buckets are uneven - 13 does not
divide by 4 - and NTILE puts the extra row in the first bucket.

The trap is the NULL. Order amounts are 7 real values - 5000,
7000, 8000, 9000, 12000, 15000, 25000 - plus order 7, a pending
quote with amount NULL. The median order is $9,000. Count the
NULL row in n and the even-count average of the two middle rows
gives $8,500 instead: COUNT(*) is 8, COUNT(amount) is 7, and the
median is a statistic over values, not rows. The Day 52 lesson
returns here: COUNT(*) counts rows, COUNT(amount) counts values,
and the median needs the value count.
"""

from __future__ import annotations

import sqlite3


def quartiles_nearest_rank(conn: sqlite3.Connection) -> tuple[int, int, int]:
    """(P25, P50, P75) by nearest rank: (105000, 112000, 145000).
    Row (0.25*n)+1 is the 4th salary, (0.75*n)+1 the 10th."""
    rows = conn.execute(
        "SELECT salary FROM (SELECT salary, "
        "ROW_NUMBER() OVER (ORDER BY salary) rn, COUNT(*) OVER () "
        "n FROM employees) WHERE rn IN "
        "(CAST(0.25*n AS INT)+1, CAST(0.5*n AS INT)+1, "
        "CAST(0.75*n AS INT)+1) ORDER BY rn"
    ).fetchall()
    return tuple(row[0] for row in rows)  # type: ignore[return-value]


def interquartile_range(conn: sqlite3.Connection) -> int:
    """The IQR: P75 - P25 = 145000 - 105000 = 40000. The middle
    half of the company earns within a $40,000 band."""
    p25, _, p75 = quartiles_nearest_rank(conn)
    return p75 - p25


def ntile_quartiles(conn: sqlite3.Connection) -> list[tuple[int, int, int, int]]:
    """NTILE(4) buckets: [(1, 4, 75000, 105000), (2, 3, 110000,
    112000), (3, 3, 120000, 145000), (4, 3, 160000, 190000)] -
    (quartile, row count, lowest salary, highest salary). The
    extra row lands in Q1 because 13 does not divide by 4."""
    rows = conn.execute(
        "SELECT q, COUNT(*), MIN(salary), MAX(salary) FROM "
        "(SELECT salary, NTILE(4) OVER (ORDER BY salary) q "
        "FROM employees) GROUP BY q ORDER BY q"
    ).fetchall()
    return [tuple(r) for r in rows]


def median_order_amount(conn: sqlite3.Connection) -> float:
    """The median order amount, NULL excluded: 9000.0. Seven real
    amounts - 5000 to 25000 - and the middle one is $9,000
    (Frank Lopez, order 8)."""
    return conn.execute(
        "SELECT AVG(amount) FROM (SELECT amount, "
        "ROW_NUMBER() OVER (ORDER BY amount) rn, COUNT(*) OVER () "
        "n FROM orders WHERE amount IS NOT NULL) "
        "WHERE rn IN ((n+1)/2, (n+2)/2)"
    ).fetchone()[0]


def median_order_amount_null_counted(conn: sqlite3.Connection) -> float:
    """The trap: count the NULL row in n and the median comes out
    8500.0 - the average of the 4th and 5th rows of an 8-row
    ordering that starts with NULL. COUNT(*) is 8, COUNT(amount)
    is 7; the median is over values, not rows."""
    return conn.execute(
        "SELECT AVG(amount) FROM (SELECT amount, "
        "ROW_NUMBER() OVER (ORDER BY amount) rn, COUNT(*) OVER () "
        "n FROM orders) WHERE rn IN ((n+1)/2, (n+2)/2)"
    ).fetchone()[0]
