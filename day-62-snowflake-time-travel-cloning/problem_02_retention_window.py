"""Day 62, problem 2: retention is a clock, and weekends eat it.

Time Travel only helps inside the retention window, and the
window depends on edition and table type (modelled from the
documented shape): standard-edition permanent tables up to
1 day, transient/temporary 0-1 day, longer settings (7 days
here, up to 90) on higher editions. The bad DELETE Fri 17:42
is discovered Mon 09:00 - 63.3 hours later. A 1-day retention
expired Sat 17:42, 39.3 hours before anyone noticed; a 7-day
retention still has 104.7 hours left. Retention is not free,
either: modelled at 2% daily churn on a 480 GB table, old
versions add 9.6 GB/day - 67.2 GB at 7 days, 864 GB at 90.
Set retention for the discovery lag you actually have (a
weekend plus a standup), not the one you wish you had.
"""

DELETE_TO_DISCOVERY_HOURS = 63.3  # Fri 17:42 -> Mon 09:00


def retention_days(conn, policy):
    return conn.execute(
        "SELECT time_travel_days FROM retention_policies "
        "WHERE policy = ?", (policy,)).fetchone()[0]


def hours_remaining(conn, policy,
                    hours_after=DELETE_TO_DISCOVERY_HOURS):
    """Hours of Time Travel left; negative means already expired."""
    return retention_days(conn, policy) * 24 - hours_after


def can_time_travel(conn, policy,
                    hours_after=DELETE_TO_DISCOVERY_HOURS):
    return hours_remaining(conn, policy, hours_after) >= 0


def retained_version_gb(days, table_gb=480, churn_pct=2):
    """Modelled storage of retained old versions."""
    return table_gb * churn_pct / 100 * days
