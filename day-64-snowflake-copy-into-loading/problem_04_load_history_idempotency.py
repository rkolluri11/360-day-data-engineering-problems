"""Day 64, problem 4: load history makes reruns idempotent.

COPY remembers which files it already loaded into a table -
load metadata retained for 64 days - and skips them on a rerun.
That one behaviour is what makes a scheduled COPY safe to
retry: the same 100 files rerun tomorrow load 0 new rows.

The three ways duplicates still happen, modelled on the same
100 files / 100,000,000 rows already in the table:

- FORCE = TRUE overrides the memory: all 100 files reload,
  the table doubles to 200,000,000 rows.
- Renamed files: the memory is keyed to the file as staged, so
  the same content under new names is not recognised - another
  100,000,000 duplicate rows, no FORCE needed.
- After the retention window: rerun on day 65 and the 64-day
  load history no longer covers the files - they load again.

The rule: never FORCE in a pipeline, keep file names stable,
and treat a stage that still holds old files as a loaded gun
once day 64 passes. PURGE or archive staged files after load.
"""
from seed import (FILE_COUNT, LOAD_HISTORY_RETENTION_DAYS,
                  ROWS_PER_FILE, TOTAL_ROWS)


def rerun_outcome(conn, day, force=False, renamed=False):
    """(files_loaded, new_rows, table_rows_after) for a rerun.

    The original load happened on day 0. Within the 64-day
    retention window COPY skips files it recognises; FORCE,
    new names, or an expired history all reload everything.
    """
    remembered = conn.execute(
        "SELECT COUNT(*) FROM load_history "
        "WHERE table_name = 'orders'").fetchone()[0]
    within_window = day <= LOAD_HISTORY_RETENTION_DAYS
    if within_window and not force and not renamed:
        return 0, 0, TOTAL_ROWS
    return remembered, remembered * ROWS_PER_FILE, \
        TOTAL_ROWS + remembered * ROWS_PER_FILE


def table_rows_if_forced(conn):
    """FORCE = TRUE on the same stage: the table doubles."""
    return rerun_outcome(conn, day=1, force=True)[2]
