# Day 58/60 · SQL: SQL for feature stores and point-in-time-correct joins — never train on the future

Day 58 of the 360-day Data Engineering series (SQL block, Days 31–60).

LinkedIn post: (link goes here once published)

## The ladder

1. **The leakage problem** — 8 training events, 8 versions of `lifetime_spend` for 3 customers. Join each event to the customer's latest version and 5 of 8 events get values from their own future: event 1 (Jan 10) is taught 900, the March value, when the true value was 100 — 9× overstated. Naive sum 4,250. A plain join on `customer_id` alone fans 8 events out to 24 rows.
2. **The as-of join** — latest version with `feature_ts <= event_ts` AND `ingested_ts <= event_ts`, tie-broken by `version_id`, via `LEFT JOIN` so unmatched events keep their row. Values: 100, 500, 450, 900, 200, 275, NULL, 50 — 7 of 8 matched, sum 2,475. The `ROW_NUMBER()` spelling returns identical rows.
3. **Ties and late-arriving corrections** — customer 1's Feb 1 value was ingested as 500, corrected to 450 effective Feb 1 but ingested Feb 3. Event 2 (Feb 2) must train on 500, what serving saw; a `feature_ts`-only join leaks the 450 correction. Event 3 (Feb 10) correctly gets 450. Customer 2 has two versions at the identical timestamps (Feb 15: 260 vs 275); `version_id DESC` picks 275 deterministically.
4. **No feature yet / staleness** — event 7 (Jan 5) predates customer 3's first feature (Feb 10): correct value is NULL, not the future 50, and the row survives. Event 8 (Jun 1) matches that 50 at 111 days old; a 30-day TTL turns it NULL — 6 of 8 matched, sum 2,425.
5. **Proving no leakage** — audit count of rows with `feature_ts > event_ts OR ingested_ts > event_ts` is 0 (naive join: 5); rows out = events in = distinct event_ids = 8 (plain join: 24); checksum `SUM(event_id * lifetime_spend)` = 9,100 under both join spellings.

## Dialect note

SQLite here; the pattern is portable. Postgres/BigQuery/Snowflake/DuckDB all support the `ROW_NUMBER()` spelling; some engines add native as-of joins (DuckDB/Snowflake `ASOF JOIN`, ksqlDB/Flink temporal joins) — but check whether the native form checks both clocks or only `feature_ts`, and what its tie-break is. Feature stores (Feast, Tecton) call this historical feature retrieval / point-in-time correctness; the SQL underneath is this join. Timestamps are ISO text here so lexicographic order is chronological — use real timestamp types in production, in one timezone.

## Run the tests

```bash
python -m venv .venv && source .venv/bin/activate
pip install pytest
python -m pytest day-58-sql-point-in-time-joins/tests/ -v
```
