# Day 57/60 · SQL: Partition pruning and clustering — make the database skip what it doesn't need to read

Day 57 of the 360-day Data Engineering series (SQL block, Days 31–60).

LinkedIn post: (link goes here once published)

## The ladder

1. **The full scan** — `fact_events` is one year: 12 months × 1,000 rows = 12,000 rows / $6,579,600. March 2025 is 1,000 rows / $548,300, but with no partitions and no index `EXPLAIN QUERY PLAN` says `SCAN fact_events`: 12,000 rows examined to return 1,000 — 11 of every 12 rows read were thrown away. The answer is correct; the work is the bug.
2. **Partition pruning** — split by the column every query filters on (the month) and March touches 1 of 12 partitions, examines 1,000 rows, skips 91.7%, same answer. Q1 range touches 3 partitions / 3,000 rows / $1,644,900. On the single table, an index on `event_month` flips the plan `SCAN` → `SEARCH ... (event_month=?)`.
3. **Clustering** — inside March, `region = 'East'` is 250 rows / $136,250. Unclustered: `SCAN` 1,000. Clustered by region (`WITHOUT ROWID`, `PRIMARY KEY (region, event_id)`): `SEARCH`, 250 examined — 97.9% of the year skipped. Cluster by `customer_id` instead and the region query is back to `SCAN`: clustering only helps the column you filter on.
4. **The pruning killers** — function on the column (`strftime('%Y-%m', event_date) = '2025-03'`: `SCAN`, same 1,000 rows, 12× examined), `OR` across columns (3,750 rows, `SCAN`), leading wildcard (`region LIKE '%ast'`, 3,000 rows, `SCAN`), and the silent one: `event_month = 202503` SEARCHes and returns 0 rows — pruned to nothing, wrong answer, no error.
5. **Proving it** — March fingerprint (count, `SUM(amount)`, `SUM(event_id * amount)`) is (1000, 548300, 1372416000) by full scan, partition, and index; East-in-March (250, 136250) clustered or not; rows examined 12,000 → 1,000 → 250; partition-vs-source reconciliation zero differing months.

## Dialect note

SQLite has no native `PARTITION BY`, so partitions are modeled as twelve per-month tables (`fact_2025_01` .. `fact_2025_12`) plus a partition-key column with an index — which is what a partitioned table is under the hood. Postgres: `PARTITION BY RANGE (event_date)`. BigQuery: `PARTITION BY DATE_TRUNC(event_date, MONTH)` + `CLUSTER BY region`. Snowflake: `CLUSTER BY (event_month, region)` on micro-partitions. Clustering here is a `WITHOUT ROWID` table whose primary key is the physical sort order. Costs are rows-examined counts and `EXPLAIN QUERY PLAN` strings, never timings — timings are flaky, rows examined is the bill.

## Run the tests

```bash
python -m venv .venv && source .venv/bin/activate
pip install pytest
python -m pytest day-57-sql-partition-pruning/tests/ -v
```
