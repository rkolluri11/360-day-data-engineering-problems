# Day 63/90 · Snowflake: micro-partitions, clustering and partition pruning — why Snowflake scans 3% of your table, or 100%

Day 63 of the 360-day Data Engineering series (Snowflake block, Days 61–90).

LinkedIn post: (link goes here once published)

**Modelled, not measured:** there is no Snowflake account behind this folder. Behaviour is modelled in Python/SQLite from Snowflake's documented shape, stated conservatively — data is stored automatically in micro-partitions (roughly 50–500 MB of uncompressed data each, columnar inside, no partition DDL, no index to build); Snowflake keeps per-partition metadata including each column's min/max, and a query prunes a partition only when that metadata proves no row inside can match; load order that correlates with the query column gives natural clustering for free; a clustering key co-locates similar key values and automatic clustering rewrites partitions in the background to maintain it, consuming credits. Table size, layouts, scan-time and reclustering-credit figures are stated assumptions in `seed.py`, small enough to check by hand — the credit figures are a model, not a Snowflake quote.

## The ladder

1. **Automatic micro-partitions + pruning** — modelled table: 1,000 micro-partitions × 100 MB uncompressed = 100 GB, 500,000,000 rows over 1,000 days. Loaded in date order, a last-30-days query scans 30 partitions (3%), prunes 970 (97%), reads 3 GB, returns 15,000,000 rows. Same rows loaded shuffled (every partition spans all 1,000 days): the same query scans all 1,000 partitions, 100 GB, same 15,000,000 rows back. Load order decided it.
2. **Predicate shape decides pruning** — widen the date range to 365 days and the natural layout scans 365 partitions (36.5%): pruning follows range width. But `status = 'REFUNDED'` scans all 1,000 — low-cardinality, present in every partition, so min/max can rule nothing out — even though REFUNDED is modelled at 2% of rows (10,000,000). Scanned is not returned. Cluster by status instead and the status query scans 250 (one of four statuses) while the date query scans all 1,000: you prune on the column you organised by.
3. **Natural clustering vs clustering key** — clustering depth (average partitions covering one day value; `SYSTEM$CLUSTERING_INFORMATION` reports the real thing, here it is computed from modelled metadata): natural 1.0 (each partition spans 1 day, 30-day query scans 30), shuffled 1,000 (span 1,000 days, scans 1,000), clustered by date ~3.0 (span 3 days, scans 32). A key gets a badly-ordered table near-natural, not perfect — and the rewriting costs credits.
4. **Reclustering cost / payback** — modelled assumptions, not a quote: 0.6 s scan per partition on a Large warehouse (8 credits/hour), one-off reclustering 25 credits, maintenance 0.5 credits/day. Scanning 968 fewer partitions saves 580.8 s = 1.291 credits per query; break-even is 20 queries — 20 days queried daily, 20 months queried monthly. Queried daily the net is +0.791 credits/day after maintenance; queried weekly, −0.316/day, a slow leak.
5. **When NOT to cluster** — monthly net (saved − maintenance): big shuffled table queried daily +23.72 credits, cluster. Already naturally clustered −15 (saves 0). Small 10-partition table −1.64 (almost nothing to prune). Low-cardinality key that doesn't match the query pattern −15. Write-heavy churn −21.28 (reclustering chases the writes). Cluster big, badly-ordered, frequently-queried tables on the column queries actually filter; leave the rest alone.

## Dialect note

The SQL in the post (`CLUSTER BY`, `SYSTEM$CLUSTERING_INFORMATION`, `ALTER TABLE ... SUSPEND RECLUSTER`) is Snowflake spelling, shown for shape, not executed. The pruning/depth/cost arithmetic here is a Python/SQLite model of the documented behaviour, not a benchmark: real micro-partition sizes, overlap and automatic-clustering credit consumption vary with data and churn — hence modelled numbers, labelled as such. This day is Snowflake-specific; the generic partition-pruning idea was SQL Day 57.

## Run the tests

```bash
python -m venv .venv && source .venv/bin/activate
pip install pytest
python -m pytest day-63-snowflake-micro-partitions-clustering/tests/ -v
```
