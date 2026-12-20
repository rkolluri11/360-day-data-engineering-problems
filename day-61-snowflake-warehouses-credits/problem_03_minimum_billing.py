"""Day 61, problem 3: per-second billing, 60-second minimum.

Once past the first minute you pay per second - but every
start/resume bills at least 60 seconds. So 120 five-second
queries that each resume a Medium bill 120 x 60s = 8 credits
for 600 seconds (0.667 credits) of actual compute: 12x.
Batching the same work 10 queries per run (12 runs of 50s,
each billed the 60s minimum) costs 0.8 credits - 90% less.
Corollary: a 5-second query on an X-Large bills 0.267 credits,
16x the same query's 0.017 on an X-Small. Tiny queries want
small warehouses and fewer resumes.
"""
from problem_01_storage_compute_sizes import credits_for

MIN_BILLED_SECONDS = 60


def billed_seconds(actual_seconds):
    return max(MIN_BILLED_SECONDS, actual_seconds)


def resume_thrash(conn, size="MEDIUM", queries=120, query_seconds=5):
    """(billed credits, compute credits) resuming per query."""
    billed = credits_for(conn, size, queries * billed_seconds(query_seconds))
    compute = credits_for(conn, size, queries * query_seconds)
    return billed, compute


def batched(conn, size="MEDIUM", queries=120, query_seconds=5, per_run=10):
    """Credits when queries share a resume, per_run at a time."""
    runs = queries // per_run
    return credits_for(conn, size, runs * billed_seconds(per_run * query_seconds))
