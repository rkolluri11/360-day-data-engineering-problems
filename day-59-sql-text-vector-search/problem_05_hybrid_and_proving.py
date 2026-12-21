"""Day 59, problem 5: hybrid search, and proving it with recall.

Production search is rarely one rung. The hybrid here: full-text
MATCH 'postgres' supplies the candidates {1, 2} (exact term, cheap,
indexed), cosine re-ranks them by meaning - doc 1 (0.9753) before
doc 2 (0.9594). Then prove it instead of eyeballing it: against
the labeled expected set {1, 2}, LIKE with the typo "postgress"
recalls 0/2 = 0.0, trigram at >= 0.2 recalls 2/2 = 1.0, and the
hybrid recalls 2/2 = 1.0. Recall on a labeled set is the search
version of rung 5 from Day 58: an audit number that fails the
build when a "small search tweak" quietly stops finding things.
Every ordering ends in a deterministic tie-break (doc id), so the
same query returns the same page on every run.
"""

from __future__ import annotations

import sqlite3

from problem_01_like_search import like_search
from problem_03_trigram_similarity import trigram_above
from problem_04_vector_similarity import COSINE_SQL

HYBRID_SQL = """
WITH candidates AS (
    SELECT rowid AS doc_id FROM docs_fts
    WHERE docs_fts MATCH 'postgres'),
ranked AS (""" + COSINE_SQL + """)
SELECT r.doc_id, r.cosine FROM ranked r
JOIN candidates c ON c.doc_id = r.doc_id
ORDER BY r.cosine DESC, r.doc_id
"""


def hybrid_ranking(conn: sqlite3.Connection) -> list[tuple]:
    """[(1, 0.9753), (2, 0.9594)]: FTS candidates, cosine order."""
    # COSINE_SQL selects (doc_id, rounded cosine) without a column
    # alias; wrap it so the outer query can name the score.
    sql = HYBRID_SQL.replace(
        "ranked AS (", "ranked(doc_id, cosine) AS (", 1)
    return conn.execute(sql).fetchall()


def recall(conn: sqlite3.Connection, found: list[int]) -> float:
    """Fraction of the labeled expected set {1, 2} that was found."""
    expected = {r[0] for r in conn.execute(
        "SELECT doc_id FROM expected_results "
        "WHERE query_name = 'postgres'")}
    return len(expected & set(found)) / len(expected)


def recall_report(conn: sqlite3.Connection) -> tuple[float, float, float]:
    """(0.0, 1.0, 1.0): LIKE-with-typo, trigram, hybrid recall.

    The typo is the honest test: users misspell, and two of the
    three methods still return the full expected set.
    """
    return (recall(conn, like_search(conn, "postgress")),
            recall(conn, trigram_above(conn, "postgress", 0.2)),
            recall(conn, [d for d, _ in hybrid_ranking(conn)]))
