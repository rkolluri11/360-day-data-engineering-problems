"""Shared seed for Day 69: Snowflake cost governance -
resource monitors, query tags, statement timeouts and
warehouse isolation - modelled.

Honesty first: there is no Snowflake account behind this
folder. Behaviour is MODELLED in Python/SQLite from
Snowflake's documented shape, stated conservatively:

- A RESOURCE MONITOR watches credit usage against a quota
  over a frequency (e.g. monthly). At trigger thresholds it
  can notify, suspend the warehouses it guards (running
  queries finish), or suspend immediately (running queries
  are cancelled). A monitor with no suspend trigger only
  ever warns - it never stops the bill.
- A QUERY_TAG set on a session labels every query that
  session runs, so warehouse metering history can be split
  by team or workload. Queries with no tag land in an
  untagged bucket nobody owns.
- STATEMENT_TIMEOUT_IN_SECONDS cancels a statement that
  runs longer than the limit; the warehouse keeps billing
  until the statement actually stops. There is no default
  "forgotten query" rescue - the timeout is the rescue.
- A monitor guards the warehouses assigned to it, so one
  warehouse per team means one team's runaway spend
  suspends one team, not everyone sharing the warehouse.

Stated assumptions, small enough to check by hand:

- Money: 1 credit = $3 modelled (real prices vary by
  edition, cloud and region - a stated assumption, not a
  quote). Monthly budget quota = 3,000 credits ($9,000).
- Burn: the account is burning 140 credits/day, so a
  30-day month lands at 4,200 credits - 1,200 over quota
  (40% over). The quota itself is exhausted on day
  3000/140 = 21.4. A 75% notify trigger fires at 2,250
  credits, day 16.1; a 100% suspend trigger caps the month
  at 3,000 credits, saving the 1,200-credit overrun
  ($3,600 modelled).
- Attribution: of a 3,000-credit month, query tags split
  analytics 1,650 (55%), data engineering 750 (25%),
  marketing 300 (10%) and untagged 300 (10%). Tagging
  coverage is 90%; without tags, 100% is one mystery line.
- The runaway: an accidental cross join on an X-Large
  warehouse (16 credits/hour) started Friday 6 PM and
  found Monday 6 AM - 60 hours, 960 credits, $2,880
  modelled, 32% of the monthly quota in one query. A
  3,600-second statement timeout caps it at 16 credits,
  saving 944 credits (98.3%).
- Isolation: 4 teams of 15 analysts each (60 people). One
  shared warehouse hitting its monitor suspends all 60;
  one warehouse per team suspends 15 - a quarter of the
  blast radius.
"""
import sqlite3

CREDIT_PRICE_USD = 3                      # modelled, stated
MONTHLY_QUOTA = 3_000                     # credits
DAILY_BURN = 140                          # credits/day
DAYS_IN_MONTH = 30
PROJECTED_MONTH = DAILY_BURN * DAYS_IN_MONTH   # 4,200
OVERRUN = PROJECTED_MONTH - MONTHLY_QUOTA      # 1,200

NOTIFY_PCT = 0.75
NOTIFY_AT = int(MONTHLY_QUOTA * NOTIFY_PCT)    # 2,250

TAGGED = {"ANALYTICS": 1_650, "DATA_ENGINEERING": 750,
          "MARKETING": 300, "UNTAGGED": 300}   # sums to 3,000

XL_CREDITS_PER_HOUR = 16
RUNAWAY_HOURS = 60                        # Fri 18:00-Mon 06:00
RUNAWAY_CREDITS = XL_CREDITS_PER_HOUR * RUNAWAY_HOURS  # 960
TIMEOUT_SECONDS = 3_600
TIMEOUT_CREDITS = XL_CREDITS_PER_HOUR * TIMEOUT_SECONDS // 3600  # 16

TEAMS = 4
ANALYSTS_PER_TEAM = 15


def create_cost_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE cost_state ("
        "quota INTEGER, daily_burn INTEGER, "
        "credit_price INTEGER, teams INTEGER)")
    conn.execute(
        "INSERT INTO cost_state VALUES (?, ?, ?, ?)",
        (MONTHLY_QUOTA, DAILY_BURN, CREDIT_PRICE_USD, TEAMS))
    conn.commit()
    return conn
