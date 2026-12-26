"""Shared seed for Day 64: Snowflake loading - stages, file
formats, COPY INTO, error handling, load history, Snowpipe -
modelled.

Honesty first: there is no Snowflake account behind this folder.
Behaviour is MODELLED in Python/SQLite from Snowflake's
documented shape, stated conservatively:

- Data lands in a STAGE first: an internal stage (Snowflake-
  managed storage, files uploaded with PUT, listed with LIST)
  or an external stage (your own cloud bucket, reached through
  a storage integration). A named FILE FORMAT describes how to
  parse the files (CSV/JSON/Parquet, delimiter, header, nulls)
  so every load parses them the same way.
- COPY INTO <table> FROM @stage loads staged files in parallel:
  the number of parallel load operations cannot exceed the
  number of files, so Snowflake recommends files of roughly
  100-250 MB compressed. One giant file loads on one thread;
  thousands of tiny files drown in per-file overhead.
- ON_ERROR decides what bad rows do: ABORT_STATEMENT (the COPY
  default) stops and rolls back the statement; SKIP_FILE (the
  Snowpipe default) skips a whole file containing errors;
  CONTINUE loads the good rows and skips the bad ones, which
  can then be inspected (the VALIDATE table function).
  VALIDATION_MODE = RETURN_ERRORS is a dry run: it reports the
  errors and loads nothing.
- COPY remembers which files it already loaded into a table
  (load metadata / load history, retained 64 days) and skips
  them on a rerun, so a plain rerun is idempotent. FORCE = TRUE
  overrides that and reloads them - duplicates. The memory is
  keyed to the file as staged, so the same content under a new
  name is not recognised and loads again; after the 64-day
  retention window the same file is eligible to load again.
- Snowpipe wraps a COPY in a pipe object and loads files
  continuously, as they arrive in a stage, on Snowflake-
  managed serverless compute - minutes of latency instead of a
  schedule, no warehouse to size or suspend. It keeps its own
  load history (14 days), separate from COPY's.

Stated assumptions, small enough to check by hand:

- The batch: 10,000 MB compressed = 100 files x 100 MB (the
  recommended size), 1,000,000 rows per file = 100,000,000 rows.
- Parallelism model (problem 2): 16 parallel load threads,
  50 MB/s per thread, plus a modelled 0.5 s fixed overhead per
  file in the tiny-file case - stated assumptions, not a
  benchmark. 100 x 100 MB: 7 waves x 2 s = 14 s; one 10,000 MB
  file: 200 s on one thread; 10,000 x 1 MB: 625 waves x 0.52 s
  = 325 s.
- Errors (problem 3): 3 of the 100 files contain 100 bad rows
  each = 300 bad rows in 100,000,000.
- Load history (problem 4): the same 100 files, rerun next day,
  with FORCE, renamed, and after 65 days.
- Snowpipe vs scheduled COPY (problem 5): one 100 MB file
  arrives every 15 minutes = 96 files, 9,600 MB/day. Small
  warehouse 2 credits/hour with the 60-second minimum billing
  from Day 61; Snowpipe modelled at an assumed 0.1 credits/GB
  and ~1 minute latency - a model, not a Snowflake quote.
"""
import sqlite3

TOTAL_MB = 10_000           # compressed batch size
FILE_MB = 100               # recommended ~100-250 MB compressed
FILE_COUNT = 100
ROWS_PER_FILE = 1_000_000
TOTAL_ROWS = FILE_COUNT * ROWS_PER_FILE

# Problem 2 parallelism model - stated assumptions, not a benchmark.
PARALLEL_THREADS = 16
MB_PER_SECOND_PER_THREAD = 50.0
TINY_FILE_OVERHEAD_SECONDS = 0.5  # modelled per-file overhead
LARGE_CREDITS_PER_HOUR = 8        # Day 61 size ladder
MIN_BILLING_SECONDS = 60          # Day 61: 60-second minimum

# Problem 3 error model.
BAD_FILES = 3
BAD_ROWS_PER_BAD_FILE = 100

# Problem 4 load-history model.
LOAD_HISTORY_RETENTION_DAYS = 64   # documented for COPY
SNOWPIPE_HISTORY_DAYS = 14         # documented for Snowpipe

# Problem 5 continuous-loading model - stated assumptions.
FILES_PER_DAY = 96                 # one every 15 minutes
SMALL_CREDITS_PER_HOUR = 2         # Day 61 size ladder
SNOWPIPE_CREDITS_PER_GB = 0.1      # MODELLED rate, not a quote
SNOWPIPE_LATENCY_MINUTES = 1.0     # modelled; docs say minutes


def _stage_files():
    """(file_name, size_mb, rows, bad_rows) for the staged batch."""
    rows = []
    for i in range(FILE_COUNT):
        bad = BAD_ROWS_PER_BAD_FILE if i < BAD_FILES else 0
        rows.append((f"orders_{i:03d}.csv.gz", FILE_MB,
                     ROWS_PER_FILE, bad))
    return rows


def create_loading_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE stage_files (
            file_name TEXT PRIMARY KEY, size_mb INTEGER,
            rows INTEGER, bad_rows INTEGER);
        CREATE TABLE load_history (
            file_name TEXT, table_name TEXT, loaded_day INTEGER);
    """)
    conn.executemany("INSERT INTO stage_files VALUES (?,?,?,?)",
                     _stage_files())
    conn.executemany(
        "INSERT INTO load_history VALUES (?, 'orders', 0)",
        [(name,) for name, *_ in _stage_files()])
    conn.commit()
    return conn
