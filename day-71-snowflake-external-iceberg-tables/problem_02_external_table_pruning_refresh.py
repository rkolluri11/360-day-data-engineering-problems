"""Day 71, problem 2: external tables - partition pruning
and the refresh trap.

An external table is metadata over files in your storage.
Partition columns in the file path let a query skip whole
partitions instead of scanning every file.

- Modelled: 730 daily partitions x 20 files = 14,600
  files. A 7-day query reads 140 files (~1%), skipping
  14,460. Without partition pruning it scans all 14,600 -
  about 104x the files.
- The trap: the file list is metadata that must refresh
  (auto-refresh or manual). Modelled refresh every 6
  hours = up to 6 hours stale. If refresh silently stops
  for 3 days, queries still succeed - on a 72-hour-old
  file list. No error, just missing data.
"""
from seed import (PRUNED_FILES_READ, REFRESH_INTERVAL_HOURS,
                  REFRESH_STOPPED_DAYS, TOTAL_FILES)


def files_read(pruned):
    if pruned:
        return PRUNED_FILES_READ           # 140 of 14,600
    return TOTAL_FILES                     # 14,600


def files_skipped():
    return TOTAL_FILES - PRUNED_FILES_READ  # 14,460


def pruned_share():
    return PRUNED_FILES_READ / TOTAL_FILES  # ~0.0096, ~1%


def unpruned_multiple():
    return TOTAL_FILES / PRUNED_FILES_READ  # ~104x


def worst_staleness_hours(refresh_stopped=False):
    if refresh_stopped:
        return REFRESH_STOPPED_DAYS * 24   # 72, silently
    return REFRESH_INTERVAL_HOURS          # 6
