"""Day 62, problem 4: Fail-safe is a boundary, not a backup plan.

After Time Travel ends, permanent tables get a further 7 days
of Fail-safe - but it is not user-accessible directly; recovery
there goes through Snowflake support, so it is a last resort,
not a self-service undo. Transient and temporary tables get no
Fail-safe at all. Modelled windows: permanent with 7-day Time
Travel = 7 + 7 = 14 days total; standard permanent = 1 + 7 = 8;
transient = 1 + 0 = 1. An incident discovered on day 10 is a
support recovery (4 Fail-safe days left) for the permanent
table and simply gone for the transient one. On day 15 both
are gone. Table type is a recovery decision made at CREATE
time, long before the incident.
"""


def protection_window(conn, policy):
    """(self-service days, fail-safe days, total days)."""
    tt, fs = conn.execute(
        "SELECT time_travel_days, fail_safe_days "
        "FROM retention_policies WHERE policy = ?",
        (policy,)).fetchone()
    return tt, fs, tt + fs


def recovery_route(conn, policy, days_after):
    """'time_travel', 'fail_safe_support' or 'gone'."""
    tt, fs, total = protection_window(conn, policy)
    if days_after <= tt:
        return "time_travel"
    if days_after <= total:
        return "fail_safe_support"
    return "gone"


def fail_safe_days_left(conn, policy, days_after):
    """Days of Fail-safe remaining (0 once past the total)."""
    _, _, total = protection_window(conn, policy)
    return max(total - days_after, 0)
