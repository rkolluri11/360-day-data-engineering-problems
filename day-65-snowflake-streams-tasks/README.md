# Day 65/90 · Snowflake: Streams and Tasks — change data capture without a pipeline babysitter

Day 65 of the 360-day Data Engineering series (Snowflake block, Days 61–90).

LinkedIn post: (link goes here once published)

**Modelled, not measured:** there is no Snowflake account behind this folder. Behaviour is modelled in Python/SQLite from Snowflake's documented shape, stated conservatively — a stream is change data capture with a bookmark (its offset) that advances only when a DML statement using the stream commits, while merely selecting from it changes nothing; a standard stream records inserts, deletes, and each update as a DELETE+INSERT pair, an append-only stream records inserts only; the usual consumer is a MERGE from the stream into a target; a task runs one SQL statement on a schedule (interval or cron), is created suspended, and chains into a DAG where a root task carries the schedule and children run AFTER their predecessors; a `WHEN SYSTEM$STREAM_HAS_DATA(...)` guard skips runs that would find an empty stream; a stream goes stale when its offset falls outside the source table's data-retention window and must then be recreated with the target resynced. Table size, daily change counts, burst pattern, credit figures and the retention window are stated assumptions in `seed.py`, small enough to check by hand — the credit figures are a model, not a Snowflake quote.

## The ladder

1. **Stream offset = bookmark** — a stream records what changed since its offset without copying the table. Modelled day on 10,000,000 orders: 120,000 inserts, 30,000 updates, 10,000 deletes = 190,000 standard-stream rows pending. SELECT to peek: still 190,000 pending, bookmark unmoved. MERGE that fails and rolls back: still 190,000, offered again on retry. Committed MERGE: 0 pending. Created with `SHOW_INITIAL_ROWS = TRUE` the stream instead opens with all 10,000,000 existing rows as inserts — a backfill switch, not a default.
2. **Standard vs append-only** — standard records everything: 120,000 inserts + 30,000 update pairs (60,000 rows, flagged `METADATA$ISUPDATE`) + 10,000 deletes = 190,000 change rows. Append-only records the 120,000 inserts and is blind to 40,000 changes — every update and delete. Right for an insert-only event log; silent corruption for a mirror, which would keep 30,000 stale versions and 10,000 rows that no longer exist.
3. **MERGE from the stream** — `MERGE INTO target USING stream`: the 190,000 stream rows collapse to 160,000 net actions (each update pair is one changed key) against a 10,000,000-row table. A full rebuild to catch the same day reprocesses 10,000,000 rows — 62.5x the rows touched, same result. Net table growth that day: +110,000, to 10,110,000. If only 160,000 rows changed, only 160,000 rows should move.
4. **Tasks, DAGs, polling cost** — a task is scheduled SQL, created suspended (no RESUME, no runs); a DAG's root carries the schedule, children run AFTER predecessors, a failure stops downstream (modelled merge -> quality check -> publish: fail the check, publish runs 0 times). Polling bill, modelled with changes landing in 24 hourly bursts: every 5 minutes unguarded = 288 wakes, 264 finding an empty stream, 9.6 credits/day on a Small warehouse at the 60-second minimum, 2.5 minutes average latency. With the `SYSTEM$STREAM_HAS_DATA` guard: 24 real runs, 0.8 credits/day, same freshness — 91.7% saved. Hourly polling is also 0.8 credits at 30 minutes latency; every 15 minutes unguarded is 3.2 credits at 7.5 minutes. Caveat: under a continuous trickle the guard passes every wake and saves nothing — then the interval itself is the cost decision.
5. **Stale streams** — the bookmark points into retained history; pause the consumer past the retention window and the stream goes stale, unreadable, no catching up. Modelled 14-day safety window (the real window depends on the table's retention setting): consume on day 14, still readable with 2,660,000 stream rows waiting; return on day 15, stale — recreate the stream and resync the full 10,000,000 rows instead of one day's 160,000 net changes, the 62.5x rebuild now mandatory. Alert on days-since-consume long before the window closes.

## Dialect note

The SQL in the post (`CREATE STREAM ... APPEND_ONLY`, `MERGE INTO ... USING stream`, `CREATE TASK ... SCHEDULE ... WHEN SYSTEM$STREAM_HAS_DATA(...) AFTER ...`, `ALTER TASK ... RESUME`) is Snowflake spelling, shown for shape, not executed. The offset, change-count, polling and stale-window arithmetic here is a Python/SQLite model of the documented behaviour, not a benchmark: real retention windows, task overhead and credit consumption vary with configuration — hence modelled numbers, labelled as such.

## Run the tests

```bash
python -m venv .venv && source .venv/bin/activate
pip install pytest
python -m pytest day-65-snowflake-streams-tasks/tests/ -v
```
