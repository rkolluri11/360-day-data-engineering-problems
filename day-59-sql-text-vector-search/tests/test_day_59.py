"""Day 59 tests: text search and vector similarity in SQL.

Same company database as Days 35-58, plus docs (8 short docs),
docs_fts (FTS5 external-content index), doc_vectors (8 docs x 4
hand-set embedding components), query_vector, and expected_results
(labeled set {1, 2} for "postgres"). All expected numbers were
verified against SQLite 3.45.1 in a prototype first: LIKE
'postgres' -> [1, 2], typo 'postgress' -> [], 'cafe' -> [] vs
'café' -> [5], 'lag' -> [3, 4] unranked; FTS 'postgres' bm25
-1.6399 (doc 1) vs -1.2454 (doc 2), 'postgres pooling' -> doc 1
alone (-3.9041), 'lag' exact tie -1.3442/-1.3442; trigram
'postgress' Jaccard 6/26 = 0.2308 for docs 1 and 2, threshold 0.2
-> [1, 2], 'kafkka' -> doc 4 at 2/18 = 0.1111; cosine ranking
6:0.9904, 1:0.9753, 2:0.9594, 3:0.9424, 7:0.5021, 8:0.4653,
4:0.2192, 5:0.0822; hybrid [(1, 0.9753), (2, 0.9594)]; recall
LIKE-typo 0.0, trigram 1.0, hybrid 1.0.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from problem_01_like_search import like_misses, like_search, table_counts
from problem_02_full_text_search import fts_search, fts_typo
from problem_03_trigram_similarity import trigram_above, trigram_ranking
from problem_04_vector_similarity import cosine_ranking, nearest
from problem_05_hybrid_and_proving import hybrid_ranking, recall_report
from seed import create_company_db


@pytest.fixture()
def conn():
    c = create_company_db()
    yield c
    c.close()


# Problem 1: LIKE
def test_table_counts(conn):
    assert table_counts(conn) == (8, 32)


def test_like_exact_term(conn):
    assert like_search(conn, "postgres") == [1, 2]
    assert like_search(conn, "lag") == [3, 4]  # storage order, no rank


def test_like_silent_misses(conn):
    assert like_misses(conn) == (0, 0, 1)  # typo, cafe, café


# Problem 2: full-text search
def test_fts_ranks_by_bm25(conn):
    assert fts_search(conn, "postgres") == [(1, -1.6399), (2, -1.2454)]


def test_fts_both_terms_narrow(conn):
    assert fts_search(conn, "postgres pooling") == [(1, -3.9041)]


def test_fts_exact_tie_broken_by_rowid(conn):
    assert fts_search(conn, "lag") == [(3, -1.3442), (4, -1.3442)]


def test_fts_typo_still_misses(conn):
    assert fts_typo(conn) == []


# Problem 3: trigram similarity
def test_trigram_typo_top_two(conn):
    ranking = trigram_ranking(conn, "postgress")
    assert ranking[0] == (1, 6, 26, 0.2308)
    assert ranking[1] == (2, 6, 26, 0.2308)
    assert ranking[2][3] < 0.2


def test_trigram_threshold_returns_expected_set(conn):
    assert trigram_above(conn, "postgress", 0.2) == [1, 2]


def test_trigram_kafkka(conn):
    assert trigram_ranking(conn, "kafkka")[0] == (4, 2, 18, 0.1111)


# Problem 4: vector similarity
def test_cosine_ranking(conn):
    assert cosine_ranking(conn) == [
        (6, 0.9904), (1, 0.9753), (2, 0.9594), (3, 0.9424),
        (7, 0.5021), (8, 0.4653), (4, 0.2192), (5, 0.0822),
    ]


def test_nearest_neighbours(conn):
    assert nearest(conn, 3) == [6, 1, 2]


def test_nearest_shares_no_keyword(conn):
    # Doc 6 wins on meaning; it never contains the word postgres.
    title, body = conn.execute(
        "SELECT title, body FROM docs WHERE id = 6").fetchone()
    assert "postgres" not in (title + body).lower()


# Problem 5: hybrid + proving
def test_hybrid_ranking(conn):
    assert hybrid_ranking(conn) == [(1, 0.9753), (2, 0.9594)]


def test_recall_report(conn):
    assert recall_report(conn) == (0.0, 1.0, 1.0)
