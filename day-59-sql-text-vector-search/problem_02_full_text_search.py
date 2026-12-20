"""Day 59, problem 2: full-text search - tokens, an index, and BM25.

The first real search rung. FTS5 tokenizes title and body into an
inverted index (term -> docs), so MATCH looks terms up instead of
scanning substrings, and bm25() scores relevance: more mentions of
rarer terms in shorter docs rank higher; lower (more negative) is
better. MATCH 'postgres' ranks doc 1 (-1.6399) above doc 2
(-1.2454) because doc 1 mentions postgres more. MATCH 'postgres
pooling' requires both terms and narrows to doc 1 alone. MATCH
'lag' ties docs 3 and 4 at exactly -1.3442 - each mentions lag
once in title, once in body - so ORDER BY bm25, rowid makes the
tie deterministic instead of engine's choice. Still exact tokens:
the typo "postgress" matches nothing here either. That is rung 3.
"""

from __future__ import annotations

import sqlite3


def fts_search(conn: sqlite3.Connection, query: str) -> list[tuple]:
    """(doc_id, bm25) ranked best-first, rowid breaks ties.

    'postgres' -> [(1, -1.6399), (2, -1.2454)];
    'postgres pooling' -> [(1, -3.9041)];
    'lag' -> [(3, -1.3442), (4, -1.3442)] - an exact tie.
    """
    return conn.execute(
        "SELECT rowid, ROUND(bm25(docs_fts), 4) FROM docs_fts "
        "WHERE docs_fts MATCH ? ORDER BY bm25(docs_fts), rowid",
        (query,)).fetchall()


def fts_typo(conn: sqlite3.Connection) -> list[tuple]:
    """[]: full-text indexes tokens, and "postgress" is not a token
    in any doc. Ranking fixed rung 1's ordering problem; spelling
    is a different problem."""
    return fts_search(conn, "postgress")
