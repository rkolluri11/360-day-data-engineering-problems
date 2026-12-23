"""Day 64, problem 2: COPY INTO parallelism is file count.

COPY INTO loads staged files in parallel, and the number of
parallel load operations cannot exceed the number of files -
which is why Snowflake recommends files of roughly 100-250 MB
compressed. Too few files and threads sit idle; too many tiny
files and per-file overhead eats the load.

Modelled, stated assumptions (seed.py), not a benchmark: the
same 10,000 MB batch, 16 parallel load threads, 50 MB/s per
thread. Right-sized, 100 files x 100 MB: each file takes
100/50 = 2 s, ceil(100/16) = 7 waves, 14 s. One giant
10,000 MB file: one thread works, 10,000/50 = 200 s. Tiny
files, 10,000 x 1 MB with a modelled 0.5 s overhead each:
0.52 s per file, ceil(10,000/16) = 625 waves, 325 s - slower
than the giant file. On a Large warehouse (8 credits/hour,
Day 61) with the 60-second minimum billing, that is 0.133 vs
0.444 vs 0.722 credits for identical bytes.
"""
import math

from seed import (LARGE_CREDITS_PER_HOUR, MB_PER_SECOND_PER_THREAD,
                  MIN_BILLING_SECONDS, PARALLEL_THREADS, TOTAL_MB,
                  TINY_FILE_OVERHEAD_SECONDS)


def load_seconds(file_count, total_mb=TOTAL_MB,
                 overhead_seconds=0.0):
    """Waves of parallel files x seconds per file."""
    file_mb = total_mb / file_count
    per_file = file_mb / MB_PER_SECOND_PER_THREAD + overhead_seconds
    waves = math.ceil(file_count / PARALLEL_THREADS)
    return waves * per_file


def credits_for_load(seconds, credits_per_hour=LARGE_CREDITS_PER_HOUR):
    """Warehouse credits, with Day 61's 60-second minimum."""
    billed = max(seconds, MIN_BILLING_SECONDS)
    return billed / 3600 * credits_per_hour


def three_shapes():
    """(label, files, seconds, credits) for the same 10,000 MB."""
    shapes = [
        ("right_sized_100x100mb", 100, 0.0),
        ("one_giant_file", 1, 0.0),
        ("tiny_10000x1mb", 10_000, TINY_FILE_OVERHEAD_SECONDS),
    ]
    return [(label, n, load_seconds(n, overhead_seconds=oh),
             credits_for_load(load_seconds(n, overhead_seconds=oh)))
            for label, n, oh in shapes]
