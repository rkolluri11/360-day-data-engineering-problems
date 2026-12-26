"""Day 64, problem 3: ON_ERROR decides what bad rows do.

300 bad rows hide in 3 of the 100 staged files (100 each) out
of 100,000,000 rows. What happens next is a setting, not fate:

- ABORT_STATEMENT (the COPY default): the first error stops
  the statement and rolls it back - 0 rows loaded, all 100
  files to fix or exclude before anything lands.
- SKIP_FILE (the Snowpipe default): the 3 files containing
  errors are skipped whole - 97,000,000 rows loaded, and
  2,999,700 perfectly good rows skipped with the 300 bad.
- CONTINUE: good rows load, bad rows are skipped and can be
  inspected afterwards (the VALIDATE table function) -
  99,999,700 loaded, 300 rejected.
- VALIDATION_MODE = RETURN_ERRORS: a dry run before loading -
  0 rows loaded, the 300 errors reported. Find the bad rows
  before they decide your night.

The rule: choose ON_ERROR on purpose, and check the rejects -
CONTINUE without a reject check is silent data loss.
"""
from seed import BAD_FILES, BAD_ROWS_PER_BAD_FILE, FILE_COUNT


def load_outcome(conn, on_error):
    """(rows_loaded, rows_rejected, files_loaded) per ON_ERROR."""
    total_rows, bad_rows, bad_files = conn.execute(
        "SELECT SUM(rows), SUM(bad_rows), "
        "SUM(bad_rows > 0) FROM stage_files").fetchone()
    if on_error == "ABORT_STATEMENT":
        return 0, bad_rows, 0
    if on_error == "SKIP_FILE":
        skipped = conn.execute(
            "SELECT SUM(rows) FROM stage_files "
            "WHERE bad_rows > 0").fetchone()[0]
        return total_rows - skipped, skipped, FILE_COUNT - bad_files
    if on_error == "CONTINUE":
        return total_rows - bad_rows, bad_rows, FILE_COUNT
    if on_error == "VALIDATION_MODE":
        return 0, bad_rows, 0
    raise ValueError(on_error)


def good_rows_lost_to_skip_file(conn):
    """Good rows SKIP_FILE throws away with the bad ones."""
    loaded, rejected, _ = load_outcome(conn, "SKIP_FILE")
    return rejected - BAD_FILES * BAD_ROWS_PER_BAD_FILE
