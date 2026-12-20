"""Day 59, problem 3: trigram similarity - search that forgives typos.

Split text into overlapping 3-character pieces (trigrams):
"postgress" -> pos, ost, stg, tgr, gre, res, ess. A typo breaks
only the trigrams it touches; the rest still match. Jaccard
similarity = shared trigrams / total distinct trigrams, computed
here in pure SQL with recursive CTEs generating the trigrams of the
query and of each title. "postgress" against the two Postgres
titles scores 6/26 = 0.2308 each - top of the list, tie broken by
doc id - and a threshold of >= 0.2 returns exactly docs {1, 2},
the labeled expected set. "kafkka" finds doc 4 at 2/18 = 0.1111.
Postgres pg_trgm does this natively with a GiST/GIN index; the
hand-rolled version shows the arithmetic the index accelerates.
"""

from __future__ import annotations

import sqlite3

TRIGRAM_SQL = """
WITH RECURSIVE
qpos(i) AS (
    SELECT 1
    UNION ALL SELECT i + 1 FROM qpos WHERE i < LENGTH(?) - 2),
q AS (SELECT DISTINCT SUBSTR(?, i, 3) AS tri FROM qpos),
tpos(doc_id, i) AS (
    SELECT id, 1 FROM docs
    UNION ALL
    SELECT t.doc_id, t.i + 1 FROM tpos t
    JOIN docs d ON d.id = t.doc_id
    WHERE t.i < LENGTH(LOWER(d.title)) - 2),
t AS (
    SELECT DISTINCT t.doc_id,
           SUBSTR(LOWER(d.title), t.i, 3) AS tri
    FROM tpos t JOIN docs d ON d.id = t.doc_id)
SELECT d.id,
       (SELECT COUNT(*) FROM t WHERE t.doc_id = d.id
          AND t.tri IN (SELECT tri FROM q)) AS shared,
       (SELECT COUNT(*) FROM q)
         + (SELECT COUNT(*) FROM t WHERE t.doc_id = d.id)
         - (SELECT COUNT(*) FROM t WHERE t.doc_id = d.id
              AND t.tri IN (SELECT tri FROM q)) AS total
FROM docs d
ORDER BY CAST(shared AS REAL) / total DESC, d.id
"""


def trigram_ranking(conn: sqlite3.Connection, query: str) -> list[tuple]:
    """(doc_id, shared, total, jaccard) for all 8 docs, best first.

    'postgress' -> docs 1 and 2 tie at (6, 26, 0.2308), then the
    rest far below. 'kafkka' -> doc 4 first at (2, 18, 0.1111).
    """
    rows = conn.execute(TRIGRAM_SQL, (query, query)).fetchall()
    return [(doc_id, shared, total, round(shared / total, 4))
            for doc_id, shared, total in rows]


def trigram_above(conn: sqlite3.Connection, query: str,
                  threshold: float) -> list[int]:
    """Doc ids at or above the Jaccard threshold, ranked order.

    ('postgress', 0.2) -> [1, 2]: the typo now returns exactly the
    labeled expected set that LIKE and FTS both missed entirely.
    """
    return [doc_id for doc_id, _, _, jac in trigram_ranking(conn, query)
            if jac >= threshold]
