# Day 69/90 · Snowflake: cost governance — resource monitors, query tags and the runaway query

Day 69 of the 360-day Data Engineering series (Snowflake block, Days 61–90).

LinkedIn post: (link goes here once published)

**Modelled, not measured:** there is no Snowflake account behind this folder. Behaviour is modelled in Python/SQLite from Snowflake's documented shape, stated conservatively — a resource monitor watches credit usage against a quota and at trigger thresholds can notify, suspend its warehouses (running queries finish), or suspend immediately (running queries are cancelled); a `QUERY_TAG` set on a session labels its queries so metering history can be split by team, with untagged queries landing in a bucket nobody owns; `STATEMENT_TIMEOUT_IN_SECONDS` cancels a statement that runs too long, and the warehouse bills until the statement actually stops; a monitor suspends the warehouses assigned to it, so one warehouse per team isolates one team's spend. Credit price ($3), quota, burn rate, team split and runaway duration are stated assumptions in `seed.py` — a model, not a Snowflake quote. Day 61 covered warehouse sizing and idle burn; this day is the governance layer above it: caps, attribution, kill switches and blast radius.

## The ladder

1. **A resource monitor is the budget with teeth** — notify triggers warn, only a suspend trigger stops spend. Modelled: 3,000-credit monthly quota, 140 credits/day burn = a 4,200-credit month, 1,200 over (40%, $3,600 at a modelled $3/credit). Quota exhausted on day 21.4; a 75% notify at 2,250 credits fires on day 16.1, while there is still time to act; a 100% suspend trigger caps the month at 3,000.
2. **Query tags say whose bill it is** — set `QUERY_TAG` on the session and every query carries the label. Modelled 3,000-credit month: analytics 1,650 (55%), data engineering 750 (25%), marketing 300 (10%), untagged 300 (10%). Tagging coverage 90% — 2,700 credits have an owner. Without tags, all 3,000 are one mystery line.
3. **The runaway query and the timeout** — an accidental cross join on an X-Large warehouse (16 credits/hour), Friday 6 PM to Monday 6 AM: 60 hours, 960 credits, $2,880 modelled — 32% of the monthly quota in one query nobody watched. `STATEMENT_TIMEOUT_IN_SECONDS = 3600` cancels it after an hour: 16 credits, saving 944 (98.3%).
4. **One warehouse per team shrinks the blast radius** — a monitor suspends the warehouses it guards. Modelled 4 teams × 15 analysts: one shared warehouse hitting its cap blocks all 60; one warehouse and monitor per team blocks 15 — a quarter of the blast radius.
5. **The full stack, or partial cover** — modelled 5 needs (cap the month, warn before the cap, attribute to a team, kill a runaway, isolate blast radius): monitor only 2 of 5, tags only 1 of 5, timeout only 1 of 5, full stack — monitor with notify + suspend, query tags, statement timeout, warehouse per team — 5 of 5 with 4 governed objects.

## Dialect note

The SQL in the post (`CREATE RESOURCE MONITOR ... WITH CREDIT_QUOTA ... TRIGGERS ON 75 PERCENT DO NOTIFY ON 100 PERCENT DO SUSPEND`, `ALTER WAREHOUSE ... SET RESOURCE_MONITOR`, `SET QUERY_TAG`, `STATEMENT_TIMEOUT_IN_SECONDS`) is Snowflake spelling, shown for shape, not executed. The credit arithmetic here is a Python/SQLite model of the documented behaviour, not a benchmark: real credit prices vary by edition, cloud and region — hence modelled numbers, labelled as such.

## Run the tests

```bash
python -m venv .venv && source .venv/bin/activate
pip install pytest
python -m pytest day-69-snowflake-cost-governance/tests/ -v
```
