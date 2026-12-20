"""Day 59, problem 4: vector similarity - meaning, not spelling.

An embedding turns text into a list of numbers (here 4 illustrative
axes: database, streaming, search, food; hand-set in the seed, not
a real model). Cosine similarity - dot product over the product of
norms - measures whether two vectors point the same way, in SQL
over a components table because SQLite has no native vector type.
The query vector for "database tuning" (0.90, 0.10, 0.30, 0) ranks
doc 6 first at 0.9904 - "Database indexing basics", which never
says "postgres" - then doc 1 (0.9753), doc 2 (0.9594), doc 3
(0.9424), with the café doc last at 0.0822. No shared spelling is
required; that is the point, and also the risk: the ranking is
only as honest as the embeddings. This brute-force join is O(n*d);
real systems add a vector type and an ANN index (pgvector HNSW).
"""

from __future__ import annotations

import sqlite3

COSINE_SQL = """
WITH dots AS (
    SELECT v.doc_id, SUM(v.value * q.value) AS dot
    FROM doc_vectors v JOIN query_vector q ON q.dim = v.dim
    GROUP BY v.doc_id),
doc_norms AS (
    SELECT doc_id, SQRT(SUM(value * value)) AS norm
    FROM doc_vectors GROUP BY doc_id),
q_norm AS (SELECT SQRT(SUM(value * value)) AS norm FROM query_vector)
SELECT d.doc_id, ROUND(d.dot / (n.norm * (SELECT norm FROM q_norm)), 4)
FROM dots d JOIN doc_norms n ON n.doc_id = d.doc_id
ORDER BY d.dot / (n.norm * (SELECT norm FROM q_norm)) DESC, d.doc_id
"""


def cosine_ranking(conn: sqlite3.Connection) -> list[tuple]:
    """(doc_id, cosine) for all 8 docs, nearest first.

    [(6, 0.9904), (1, 0.9753), (2, 0.9594), (3, 0.9424),
     (7, 0.5021), (8, 0.4653), (4, 0.2192), (5, 0.0822)].
    Doc 6 wins without sharing the word "postgres" with anything.
    """
    return conn.execute(COSINE_SQL).fetchall()


def nearest(conn: sqlite3.Connection, k: int) -> list[int]:
    """Top-k doc ids by cosine: nearest(3) -> [6, 1, 2]."""
    return [doc_id for doc_id, _ in cosine_ranking(conn)[:k]]
