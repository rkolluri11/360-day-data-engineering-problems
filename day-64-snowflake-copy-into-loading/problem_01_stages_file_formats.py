"""Day 64, problem 1: stages and file formats - land, then load.

Loading into Snowflake is two steps, not one. Files first land
in a STAGE: an internal stage (Snowflake-managed storage; you
PUT files up and LIST what is there) or an external stage (your
own S3/GCS/Azure bucket, reached through a storage integration
so no cloud keys sit in SQL). A named FILE FORMAT then describes
how to parse them - type, delimiter, header rows, null strings -
defined once, reused by every load, so parsing rules cannot
drift between jobs.

Model: the staged batch is 100 files x 100 MB compressed =
10,000 MB, 1,000,000 rows per file = 100,000,000 rows, listed
from the stage the way LIST @stage would show them. The stage
is the landing zone you can inspect before anything touches a
table: count the files, check the sizes, then COPY.
"""
from seed import FILE_COUNT, FILE_MB, ROWS_PER_FILE


def stage_listing(conn):
    """(files, total MB, total rows) as LIST @stage would show."""
    files, mb, rows = conn.execute(
        "SELECT COUNT(*), SUM(size_mb), SUM(rows) "
        "FROM stage_files").fetchone()
    return files, mb, rows


def batch_totals():
    """(files, MB, rows) for the modelled batch, by construction."""
    return FILE_COUNT, FILE_COUNT * FILE_MB, FILE_COUNT * ROWS_PER_FILE


def files_matching(conn, pattern):
    """Files a COPY ... PATTERN would pick up from the stage."""
    return conn.execute(
        "SELECT COUNT(*) FROM stage_files "
        "WHERE file_name LIKE ?", (pattern,)).fetchone()[0]
