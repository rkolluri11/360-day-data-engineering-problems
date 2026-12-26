"""Shared seed for Day 71: Snowflake external tables and
Apache Iceberg tables - query data in your own bucket
without copying it in - modelled.

Honesty first: there is no Snowflake account behind this
folder. Behaviour is MODELLED in Python/SQLite from the
documented shape, stated conservatively:

- COPY-IN (Day 64) loads files from your cloud storage
  into a native Snowflake table: a second copy, refreshed
  by a load pipeline, as stale as the last load.
- An EXTERNAL TABLE is a Snowflake object over files that
  stay in your storage (external stage). Snowflake keeps
  file-level metadata; partition columns in the path let
  queries prune files. That metadata must be REFRESHED
  (auto-refresh from cloud events, or manual ALTER ...
  REFRESH) - new files are invisible until it happens,
  and queries still succeed on the old file list.
- An ICEBERG TABLE keeps Parquet data files plus Iceberg
  metadata (snapshots, manifests) in your own storage,
  reached through an external volume. Each commit is a
  new snapshot: time travel and rollback are pointer
  moves in the catalog. The CATALOG holds the current
  snapshot pointer - Snowflake can be the catalog, or an
  external catalog (REST/Glue-style) can, which is what
  lets other engines read/write the same table.
- Query-in-place is not free compute: queries still burn
  warehouse credits. What you avoid is duplicated storage
  and the load pipeline. Governance (Day 68 masking/row
  access) is an engine/catalog layer on top, and support
  varies by table/catalog type - check before promising.

Stated assumptions, small enough to check by hand:

- Money: 1 credit = $3 modelled (real prices vary by
  edition, cloud and region - a stated assumption, not a
  quote). Warehouse rates modelled from Day 61's ladder:
  Medium 4 credits/hour, Large 8 credits/hour.
- Copy-in vs query-in-place: one 4,800 GB dataset already
  in your bucket. Copying in duplicates 4,800 GB (9,600 GB
  stored in total) and a nightly load is up to 24 hours
  stale. Querying in place duplicates 0 GB; modelled
  freshness is the 15-minute landing/commit cadence.
- External-table pruning: 730 daily partitions x 20 files
  = 14,600 files. A 7-day query with partition pruning
  reads 140 files (~1%), skipping 14,460; without pruning
  it scans all 14,600 - about 104x the files. Refresh
  modelled every 6 hours (worst-case 6 hours stale); a
  refresh silently stopped for 3 days = 72 hours stale
  while queries keep succeeding.
- Iceberg snapshots: 180,000,000 rows; a bad delete removes
  3,600,000 (2%). Rollback to the previous snapshot is 1
  catalog pointer move restoring all 3,600,000. Retention
  modelled at 4 commits/day x 30 days = 120 snapshots,
  metadata a modelled 1.2 GB (0.025% of the 4,800 GB).
- Multi-engine: 3 engines each copying in = 3 copies,
  14,400 GB duplicated, 3 pipelines, 3 metastores. One
  Iceberg table + 1 external catalog = 4,800 GB stored
  once, 0 GB duplicated, 3 engines on the same snapshots.
  Leaving Snowflake: native table means exporting 4,800 GB;
  Iceberg in your bucket means 0 GB to move.
- Cost: nightly load 2 hours on Large (8 credits/hour) x
  30 nights = 480 credits/month ($1,440 modelled). Query
  workload modelled equal either way: 2 hours/day on
  Medium (4 credits/hour) x 30 days = 240 credits/month
  ($720). Iceberg maintenance (compaction/snapshot expiry)
  a modelled 30 credits/month ($90). Totals: copy-in 720
  credits/month ($2,160) vs Iceberg 270 ($810) - a modelled
  saving of 450 credits/month ($1,350), before any real
  query-performance difference, which this model does not
  claim.
"""
import sqlite3

CREDIT_PRICE_USD = 3                      # modelled, stated

DATASET_GB = 4_800
COPY_DUPLICATED_GB = DATASET_GB           # 4,800 second copy
COPY_TOTAL_STORED_GB = 2 * DATASET_GB     # 9,600
COPY_MAX_STALENESS_HOURS = 24             # nightly load
IN_PLACE_DUPLICATED_GB = 0
IN_PLACE_FRESHNESS_MINUTES = 15           # landing/commit

PARTITIONS = 730                          # 2 years, daily
FILES_PER_PARTITION = 20
TOTAL_FILES = PARTITIONS * FILES_PER_PARTITION   # 14,600
QUERY_DAYS = 7
PRUNED_FILES_READ = QUERY_DAYS * FILES_PER_PARTITION  # 140
REFRESH_INTERVAL_HOURS = 6
REFRESH_STOPPED_DAYS = 3

TOTAL_ROWS = 180_000_000
DELETED_ROWS = 3_600_000                  # 2% bad delete
COMMITS_PER_DAY = 4
RETENTION_DAYS = 30
SNAPSHOTS_RETAINED = COMMITS_PER_DAY * RETENTION_DAYS  # 120
METADATA_GB = 1.2                         # modelled

ENGINES = 3
PER_ENGINE_DUPLICATED_GB = ENGINES * DATASET_GB  # 14,400

LARGE_CREDITS_PER_HOUR = 8
LOAD_HOURS_PER_NIGHT = 2
NIGHTS_PER_MONTH = 30
LOAD_CREDITS_MONTH = (LARGE_CREDITS_PER_HOUR
                      * LOAD_HOURS_PER_NIGHT
                      * NIGHTS_PER_MONTH)        # 480

MEDIUM_CREDITS_PER_HOUR = 4
QUERY_HOURS_PER_DAY = 2
DAYS_PER_MONTH = 30
QUERY_CREDITS_MONTH = (MEDIUM_CREDITS_PER_HOUR
                       * QUERY_HOURS_PER_DAY
                       * DAYS_PER_MONTH)         # 240

MAINTENANCE_CREDITS_MONTH = 30            # modelled


def create_lakehouse_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE lakehouse_state ("
        "dataset_gb INTEGER, total_files INTEGER, "
        "credit_price INTEGER, engines INTEGER)")
    conn.execute(
        "INSERT INTO lakehouse_state VALUES (?, ?, ?, ?)",
        (DATASET_GB, TOTAL_FILES, CREDIT_PRICE_USD, ENGINES))
    conn.commit()
    return conn
