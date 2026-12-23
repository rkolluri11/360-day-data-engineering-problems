"""Day 61, problem 4: resize for one query, multi-cluster for queues.

Model assumption, stated plainly: one cluster runs 8 queries
concurrently; extra queries queue. 32 queries of 60s on one
Medium cluster take 4 waves = 240s elapsed (90s average wait)
and 0.267 credits. Four Medium clusters run all 32 at once:
60s elapsed, no wait, the SAME 0.267 credits - you pay for
cluster-time, and parallelism just spends it sooner. Resizing
to Large (each query halves to 30s, still 8 at a time) gives
120s elapsed, same credits again. But one single 240s query
gains nothing from extra clusters - it runs on one cluster;
only resize (or better SQL) speeds it up.
"""
import math

from problem_01_storage_compute_sizes import credits_for

CONCURRENCY_PER_CLUSTER = 8  # model assumption


def queue_report(conn, size="MEDIUM", clusters=1, queries=32,
                 query_seconds=60):
    """(elapsed_s, avg_wait_s, credits) for a burst of queries."""
    capacity = CONCURRENCY_PER_CLUSTER * clusters
    waves = math.ceil(queries / capacity)
    elapsed = waves * query_seconds
    waits = [(i // capacity) * query_seconds for i in range(queries)]
    credits = clusters * credits_for(conn, size, elapsed)
    return elapsed, sum(waits) / queries, credits


def single_query(conn, size="MEDIUM", clusters=4, query_seconds=240):
    """One query uses one cluster, however many exist."""
    return query_seconds, credits_for(conn, size, query_seconds)
