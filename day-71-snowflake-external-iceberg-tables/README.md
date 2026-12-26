# Day 71/90 · Snowflake: external tables and Apache Iceberg tables — query your own bucket, no copy-in

Day 71 of the 360-day Data Engineering series (Snowflake block, Days 61–90).

LinkedIn post: (link goes here once published)

**Modelled, not measured:** there is no Snowflake account behind this folder. Behaviour is modelled in Python/SQLite from the documented shape, stated conservatively — copy-in (Day 64) loads files from your cloud storage into a native Snowflake table, a second copy refreshed by a load pipeline; an external table is a Snowflake object over files that stay in your storage, with file-level metadata that must be refreshed (auto-refresh or manual) before new files are visible, and partition columns in the path let queries prune files; an Apache Iceberg table keeps Parquet data plus snapshot metadata in your own storage, reached through an external volume, each commit a new snapshot so time travel and rollback are catalog pointer moves, and an external catalog is what lets other engines read/write the same table. Query-in-place still burns warehouse credits — what you avoid is duplicated storage and the load pipeline — and governance (Day 68 masking/row access) is a layer on top whose support varies by table/catalog type. Credit price ($3), dataset size, file counts, commit cadence and maintenance credits are stated assumptions in `seed.py` — a model, not a Snowflake quote. Day 64 loaded data in and Day 70 shared across accounts; this day is data staying in your bucket, queried in place, readable by other engines.

## The ladder

1. **Copy-in vs query-in-place** — modelled 4,800 GB already in your bucket. Copying in duplicates 4,800 GB (9,600 GB stored in total) and a nightly load leaves the copy up to 24 hours stale. Querying in place duplicates 0 GB, stores 4,800 GB once, and modelled freshness is the 15-minute landing/commit cadence.
2. **External tables: pruning and the refresh trap** — modelled 730 daily partitions × 20 files = 14,600 files. A 7-day query with partition pruning reads 140 files (~1%), skipping 14,460; without pruning it scans all 14,600, about 104x the files. The trap: the file list is metadata that must refresh — modelled every 6 hours (up to 6 hours stale), and a refresh silently stopped for 3 days leaves queries succeeding on a 72-hour-old file list.
3. **Iceberg snapshots: rollback on an open format** — every commit is a snapshot; the catalog points at the current one. Modelled 180,000,000 rows, a bad delete removes 3,600,000 (2%): rollback is 1 pointer move restoring all 3,600,000, and the same snapshots give time-travel queries. Retention modelled at 4 commits/day × 30 days = 120 snapshots, metadata a modelled 1.2 GB (0.025% of the data).
4. **Many engines, one catalog** — 3 engines each copying in means 14,400 GB duplicated, 3 pipelines, 3 metastores. One Iceberg table + 1 external catalog means 4,800 GB stored once, 0 GB duplicated, 3 engines on the same snapshots (concurrent writers still need conflict handling). Exit test: a native table means exporting 4,800 GB to leave; Iceberg in your bucket means 0 GB to move.
5. **Governance + cost, full stack** — queries still cost: modelled equal query workload 240 credits/month ($720) either way. Copy-in adds a 480-credit/month nightly load ($1,440) for 720 credits/month total ($2,160); Iceberg adds modelled maintenance of 30 credits/month ($90) for 270 total ($810) — a modelled saving of 450 credits/month ($1,350), before any real query-speed difference. Modelled 5 needs (no duplicated storage, 15-minute freshness, rollback, multi-engine/no lock-in, governed access): copy-in 2 of 5, external table only 1 of 5, Iceberg only 4 of 5, full stack — Iceberg + external catalog + governed policies + maintenance runbook — 5 of 5 with 4 governed objects.

## Dialect note

The SQL in the post (`CREATE ICEBERG TABLE ... CATALOG = 'SNOWFLAKE' EXTERNAL_VOLUME = ... BASE_LOCATION = ...`, `CREATE EXTERNAL TABLE ... LOCATION = @stage/... FILE_FORMAT = (TYPE = PARQUET) AUTO_REFRESH = TRUE`) is Snowflake spelling, shown for shape, not executed. The arithmetic here is a Python/SQLite model of the documented behaviour, not a benchmark: real credit prices vary by edition, cloud and region, and real query performance on external/Iceberg tables varies with layout and workload — hence modelled numbers, labelled as such.

## Run the tests

```bash
python -m venv .venv && source .venv/bin/activate
pip install pytest
python -m pytest day-71-snowflake-external-iceberg-tables/tests/ -v
```
