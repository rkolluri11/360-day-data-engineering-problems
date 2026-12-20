# Day 59/60 · SQL: Text search and vector similarity in SQL — finding "close enough"

Day 59 of the 360-day Data Engineering series (SQL block, Days 31–60).

LinkedIn post: (link goes here once published)

## The ladder

1. **LIKE, the silent miss** — 8 short docs. `'%postgres%'` finds docs 1 and 2; the typo `'%postgress%'` finds 0; `'%cafe%'` misses doc 5 ("Café menu data import") because é ≠ e, while `'%café%'` finds it. `'%lag%'` returns docs 3 and 4 in storage order — LIKE has no ranking, and the leading wildcard defeats a B-tree index.
2. **Full-text search + BM25** — FTS5 tokenizes into an inverted index; `MATCH 'postgres'` ranks doc 1 (bm25 −1.6399) above doc 2 (−1.2454) on mention count, `MATCH 'postgres pooling'` narrows to doc 1 alone (−3.9041), and `MATCH 'lag'` ties docs 3 and 4 at exactly −1.3442, broken deterministically by rowid. The typo still matches nothing — tokens are exact.
3. **Trigram similarity** — overlapping 3-character pieces + Jaccard, in pure SQL via recursive CTEs. "postgress" vs the Postgres titles scores 6/26 = 0.2308 each; threshold ≥ 0.2 returns exactly docs {1, 2}. "kafkka" finds doc 4 at 2/18 = 0.1111.
4. **Vector similarity** — 4-dimension hand-set embeddings stored one component per row (no native vector type in SQLite), cosine computed in SQL. The "database tuning" query vector ranks doc 6 first (0.9904, "Database indexing basics" — never says "postgres"), then 1 (0.9753), 2 (0.9594), 3 (0.9424); café doc last (0.0822).
5. **Hybrid + proving it** — FTS `MATCH 'postgres'` candidates {1, 2} re-ranked by cosine: doc 1 (0.9753) before doc 2 (0.9594). Recall against the labeled expected set {1, 2}: LIKE-with-typo 0/2 = 0.0, trigram 2/2 = 1.0, hybrid 2/2 = 1.0. Deterministic tie-breaks (doc id) everywhere.

## Dialect note

SQLite here; the ideas are portable, the spellings are not. FTS5 + `bm25()` is SQLite's full-text (Postgres: `tsvector`/`tsquery` + `ts_rank`; Snowflake and BigQuery have their own search functions). The trigram Jaccard is hand-rolled SQL; Postgres `pg_trgm` does it natively with a GiST/GIN index. Cosine over a components table is O(n·d) brute force — real systems store a native vector type with an ANN index (pgvector HNSW/IVFFlat, Snowflake `VECTOR`, BigQuery vector search). The seed embeddings are hand-set illustrative axes (database / streaming / search / food), not output of a real embedding model; every number here is arithmetic on those values, and a production ranking is only as honest as the model that produced the vectors.

## Run the tests

```bash
python -m venv .venv && source .venv/bin/activate
pip install pytest
python -m pytest day-59-sql-text-vector-search/tests/ -v
```
