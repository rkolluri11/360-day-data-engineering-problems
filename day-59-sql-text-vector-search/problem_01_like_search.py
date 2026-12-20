"""Day 59, problem 1: LIKE - substring search and its silent misses.

The beginner foothold. LIKE '%term%' asks one question: does this
exact substring appear? On the 8 seed docs, '%postgres%' finds docs
1 and 2 - and that is where the good news ends. The typo
'%postgress%' finds 0: one extra letter and the answer is empty,
with no hint that docs 1 and 2 exist. '%cafe%' misses doc 5
("Café menu data import") because é is a different character from
e; only '%café%' finds it. And '%lag%' returns docs 3 and 4 in
storage order - LIKE has no opinion about which is more relevant.
The leading wildcard also defeats a normal B-tree index, so this is
a scan wearing a search costume. Exact match is a filter, not a
search engine.
"""

from __future__ import annotations

import sqlite3


def table_counts(conn: sqlite3.Connection) -> tuple[int, int]:
    """(8, 32): 8 docs, 32 vector components (8 docs x 4 dims)."""
    docs = conn.execute("SELECT COUNT(*) FROM docs").fetchone()[0]
    comps = conn.execute("SELECT COUNT(*) FROM doc_vectors").fetchone()[0]
    return docs, comps


def like_search(conn: sqlite3.Connection, term: str) -> list[int]:
    """Doc ids whose title or body contains the substring, id order.

    'postgres' -> [1, 2]; 'postgress' (typo) -> []; 'cafe' -> []
    (doc 5 spells it café); 'café' -> [5]; 'lag' -> [3, 4] with no
    ranking between them.
    """
    pat = f"%{term}%"
    return [r[0] for r in conn.execute(
        "SELECT id FROM docs WHERE title LIKE ? OR body LIKE ? "
        "ORDER BY id", (pat, pat))]


def like_misses(conn: sqlite3.Connection) -> tuple[int, int, int]:
    """(0, 0, 1): typo hits, unaccented hits, accented hits.

    The two zeroes are the lesson: LIKE fails silently. The user
    who typed "postgress" or "cafe" gets an empty page and no
    signal that the docs exist under a slightly different spelling.
    """
    return (len(like_search(conn, "postgress")),
            len(like_search(conn, "cafe")),
            len(like_search(conn, "café")))
