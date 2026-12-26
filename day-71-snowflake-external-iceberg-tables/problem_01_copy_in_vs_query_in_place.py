"""Day 71, problem 1: copy it in, or query it in place?

The dataset already sits in your own bucket: modelled
4,800 GB. Day 64 loaded data IN. This day asks whether
it has to move at all.

- Copy-in: a second 4,800 GB inside Snowflake (9,600 GB
  stored in total), refreshed by a nightly load, so the
  copy is up to 24 hours stale.
- Query-in-place (external/Iceberg table): 0 GB duplicated,
  4,800 GB stored once, modelled freshness 15 minutes -
  the landing/commit cadence of the source files.
"""
from seed import (COPY_DUPLICATED_GB, COPY_MAX_STALENESS_HOURS,
                  COPY_TOTAL_STORED_GB, DATASET_GB,
                  IN_PLACE_DUPLICATED_GB,
                  IN_PLACE_FRESHNESS_MINUTES)


def duplicated_gb(mode):
    if mode == "COPY_IN":
        return COPY_DUPLICATED_GB          # 4,800
    return IN_PLACE_DUPLICATED_GB          # 0


def total_stored_gb(mode):
    if mode == "COPY_IN":
        return COPY_TOTAL_STORED_GB        # 9,600
    return DATASET_GB                      # 4,800, once


def max_staleness_hours(mode):
    if mode == "COPY_IN":
        return COPY_MAX_STALENESS_HOURS    # 24, nightly load
    return IN_PLACE_FRESHNESS_MINUTES / 60  # 0.25 = 15 min
