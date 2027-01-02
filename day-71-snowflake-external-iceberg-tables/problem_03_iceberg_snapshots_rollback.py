"""Day 71, problem 3: Iceberg snapshots - time travel and
rollback on an open format.

Every Iceberg commit is a new snapshot of the table; the
catalog points at the current one. Rolling back is moving
that pointer, not reloading data.

- Modelled: 180,000,000 rows. A bad delete removes
  3,600,000 rows (2%). Rollback to the previous snapshot:
  1 pointer move, all 3,600,000 rows back. The same
  snapshots give time-travel queries as of an earlier
  commit - Day 62's idea, on files in your bucket.
- Retention modelled: 4 commits/day x 30 days = 120
  snapshots kept, metadata a modelled 1.2 GB - 0.025% of
  the 4,800 GB of data. Snapshots are cheap; expiring old
  ones is still a job someone must own.
"""
from seed import (DATASET_GB, DELETED_ROWS, METADATA_GB,
                  SNAPSHOTS_RETAINED, TOTAL_ROWS)


def deleted_share():
    return DELETED_ROWS / TOTAL_ROWS       # 0.02 = 2%


def rows_after_bad_delete():
    return TOTAL_ROWS - DELETED_ROWS       # 176,400,000


def rows_restored_by_rollback():
    return DELETED_ROWS                    # 3,600,000


def rollback_actions():
    return 1                               # 1 pointer move


def snapshots_retained():
    return SNAPSHOTS_RETAINED              # 120


def metadata_share_of_data():
    return METADATA_GB / DATASET_GB        # 0.00025 = 0.025%
