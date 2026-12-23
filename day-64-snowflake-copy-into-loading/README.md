# Day 64/90 · Snowflake: stages, COPY INTO and Snowpipe — why the same 10 GB loads in 14 seconds, 200, or 325

Day 64 of the 360-day Data Engineering series (Snowflake block, Days 61–90).

LinkedIn post: (link goes here once published)

**Modelled, not measured:** there is no Snowflake account behind this folder. Behaviour is modelled in Python/SQLite from Snowflake's documented shape, stated conservatively — files land in a stage first (internal, Snowflake-managed, via PUT/LIST; or external, your own cloud bucket through a storage integration), a named file format describes how to parse them, and COPY INTO loads staged files in parallel, with parallel operations bounded by file count (hence the documented recommendation of roughly 100–250 MB compressed files); ON_ERROR decides what bad rows do (ABORT_STATEMENT is the COPY default, SKIP_FILE the Snowpipe default, CONTINUE skips bad rows), VALIDATION_MODE = RETURN_ERRORS dry-runs without loading; COPY remembers loaded files for 64 days and skips them on a rerun unless FORCE = TRUE, while Snowpipe loads files continuously on serverless compute and keeps its own 14-day load history. Batch size, thread count, throughput, overhead and credit figures are stated assumptions in `seed.py`, small enough to check by hand — the credit figures are a model, not a Snowflake quote.

## The ladder

1. **Stages + file formats** — loading is two steps: land files in a stage, then COPY them into a table. Internal stage = Snowflake-managed storage (PUT up, LIST to inspect); external stage = your bucket via a storage integration, no cloud keys in SQL. A named file format (type, delimiter, header, nulls) is defined once and reused, so parsing cannot drift between jobs. Modelled batch: 100 files × 100 MB compressed = 10,000 MB, 1,000,000 rows per file = 100,000,000 rows, inspectable in the stage before anything touches a table.
2. **COPY INTO + file sizing** — parallelism is bounded by file count. Modelled (16 load threads, 50 MB/s each): 100 × 100 MB loads in 14 s (7 waves × 2 s); one giant 10,000 MB file takes 200 s on a single thread; 10,000 × 1 MB tiny files take 325 s once a modelled 0.5 s per-file overhead lands (625 waves × 0.52 s) — slower than the giant file. On a Large (8 credits/hour) with the 60-second minimum billing: 0.133 vs 0.444 vs 0.722 credits for identical bytes.
3. **Error handling** — 300 bad rows in 3 of 100 files, out of 100,000,000 rows. ABORT_STATEMENT (COPY default): 0 rows loaded, statement rolled back. SKIP_FILE (Snowpipe default): 97,000,000 loaded, 2,999,700 good rows skipped with the 300 bad. CONTINUE: 99,999,700 loaded, 300 rejected and inspectable via VALIDATE. VALIDATION_MODE = RETURN_ERRORS: dry run, 0 loaded, 300 errors reported first. Choose ON_ERROR on purpose; CONTINUE without a reject check is silent data loss.
4. **Load history + idempotency** — COPY remembers loaded files for 64 days and skips them on a rerun: rerun the same 100 files tomorrow, 0 new rows. FORCE = TRUE overrides the memory and doubles the table to 200,000,000 rows. The same content under renamed files is not recognised and duplicates without FORCE. Rerun on day 65, past the retention window, and the files load again. Never FORCE in a pipeline; keep names stable; purge or archive staged files after load.
5. **Snowpipe vs scheduled COPY** — one 100 MB file every 15 minutes = 96 files, 9,600 MB/day. Scheduled COPY on a Small warehouse (2 credits/hour, 60-second minimum per run): hourly = 0.8 credits/day at 30 minutes average latency; every 15 minutes = 3.2 credits/day at 7.5 minutes, the minimum billing charging for a warehouse that mostly waits; daily = 0.033 credits at 12 hours. Snowpipe (serverless, modelled ~1 minute latency, modelled 0.1 credits/GB): 0.96 credits/day — roughly the hourly COPY bill with minute-level freshness. Its load history is separate (14 days), so loading the same files both ways duplicates.

## Dialect note

The SQL in the post (`CREATE STAGE`, `CREATE FILE FORMAT`, `COPY INTO ... ON_ERROR`, `VALIDATION_MODE`, `CREATE PIPE ... AUTO_INGEST`) is Snowflake spelling, shown for shape, not executed. The parallelism, error, load-history and cost arithmetic here is a Python/SQLite model of the documented behaviour, not a benchmark: real load throughput, per-file overhead and Snowpipe credit consumption vary with data and configuration — hence modelled numbers, labelled as such.

## Run the tests

```bash
python -m venv .venv && source .venv/bin/activate
pip install pytest
python -m pytest day-64-snowflake-copy-into-loading/tests/ -v
```
