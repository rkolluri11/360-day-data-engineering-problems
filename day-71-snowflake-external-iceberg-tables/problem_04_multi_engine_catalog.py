"""Day 71, problem 4: many engines, one table - the catalog
as the single source of truth.

Day 70 shared across Snowflake accounts. This rung is
across ENGINES: Snowflake, Spark, a SQL engine - each
wanting the same 4,800 GB.

- Per-engine copies: 3 engines x 4,800 GB = 14,400 GB
  duplicated, 3 load pipelines, 3 metastores, 3 versions
  of the truth ageing independently.
- One Iceberg table + 1 external catalog: 4,800 GB stored
  once, 0 GB duplicated, all 3 engines reading/writing
  the same snapshots. The catalog pointer is the truth;
  concurrent writers still need conflict handling - the
  format coordinates, it does not magic conflicts away.
- Exit test: leaving Snowflake with a native table means
  exporting 4,800 GB. Iceberg data + metadata already in
  your bucket means 0 GB to move - no lock-in on the data.
"""
from seed import DATASET_GB, ENGINES, PER_ENGINE_DUPLICATED_GB


def duplicated_gb(mode):
    if mode == "PER_ENGINE_COPIES":
        return PER_ENGINE_DUPLICATED_GB    # 14,400
    return 0                               # one table


def pipelines_to_run(mode):
    if mode == "PER_ENGINE_COPIES":
        return ENGINES                     # 3 load pipelines
    return 1                               # 1 table to maintain


def sources_of_truth(mode):
    if mode == "PER_ENGINE_COPIES":
        return ENGINES                     # 3 metastores
    return 1                               # 1 catalog pointer


def gb_to_move_on_exit(mode):
    if mode == "NATIVE":
        return DATASET_GB                  # export 4,800 GB
    return 0                               # already in your bucket
