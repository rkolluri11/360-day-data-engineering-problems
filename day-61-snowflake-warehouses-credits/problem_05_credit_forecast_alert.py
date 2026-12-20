"""Day 61, problem 5: forecast the burn, alert before the cap.

Credits are a budget, so treat them like one. Seed: 720 credits
used in 12 days = 60/day, against a 1,500-credit month with 18
days left. At this rate the month lands at 1,800 - 300 over -
the cap is hit in 13 days (day 25) and an 80% alert (1,200
credits, the resource-monitor idea) fires in 8 days (day 20),
while there is still time to act. Cutting 20 credits/day of
idle burn (problem 2) brings the forecast to 1,440: under
budget, no heroics. The alert nobody set is the invoice
everybody reads.
"""


def burn_summary(conn):
    """(days, credits used, avg per day) from daily_burn."""
    days, used = conn.execute(
        "SELECT COUNT(*), SUM(credits) FROM daily_burn").fetchone()
    return days, used, used / days


def forecast(conn, budget=1500, days_left=18, cut_per_day=0):
    """(projected month total, over/under vs budget)."""
    _, used, avg = burn_summary(conn)
    projected = used + (avg - cut_per_day) * days_left
    return projected, projected - budget


def days_until(conn, threshold):
    """Days at current burn until cumulative credits hit threshold."""
    _, used, avg = burn_summary(conn)
    return (threshold - used) / avg
