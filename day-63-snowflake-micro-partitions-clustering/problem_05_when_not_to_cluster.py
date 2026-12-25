"""Day 63, problem 5: when NOT to cluster.

A clustering key is not a default. Score it monthly: credits
saved by pruning minus automatic-clustering maintenance.
Modelled scenarios (seed.py), same cost assumptions as
problem 4:

- big shuffled table, date query daily: saves 38.7 credits,
  maintenance 15, net +23.7 - cluster.
- already naturally clustered: saves 0, maintenance 15,
  net -15 - the key buys nothing; load order already did it.
- small 10-partition table: saves 0.36, maintenance 2,
  net -1.64 - there is almost nothing to prune.
- low-cardinality key that does not match the query pattern
  (clustered by status, queried by date): saves 0, net -15.
- write-heavy churn: saves 38.7, maintenance 60, net -21.3 -
  reclustering chases the writes; fix the load order or
  suspend automatic clustering instead.

Rule: cluster big, badly-ordered, frequently-queried tables on
the column the queries actually filter. Everything else, leave
alone.
"""
from problem_04_reclustering_cost import credits_per_partition_scan


def scenario_report(conn, name):
    """(saved/month, maintenance/month, net/month, verdict)."""
    before, after, queries, maintenance = conn.execute(
        """SELECT scanned_before, scanned_after, queries_per_month,
                  maintenance_credits_per_month
           FROM cluster_scenarios WHERE name = ?""", (name,)).fetchone()
    saved = (before - after) * credits_per_partition_scan() * queries
    net = saved - maintenance
    return saved, maintenance, net, "cluster" if net > 0 else "do_not_cluster"


def all_verdicts(conn):
    names = [r[0] for r in conn.execute(
        "SELECT name FROM cluster_scenarios ORDER BY name")]
    return {name: scenario_report(conn, name) for name in names}
