# Day 66/90 · Snowflake: Dynamic Tables vs Streams+Tasks — the declarative pipeline decision

Day 66 of the 360-day Data Engineering series (Snowflake block, Days 61–90).

LinkedIn post: (link goes here once published)

**Modelled, not measured:** there is no Snowflake account behind this folder. Behaviour is modelled in Python/SQLite from Snowflake's documented shape, stated conservatively — a dynamic table is one declarative SELECT plus a `TARGET_LAG` freshness contract (how stale the result may get, or `DOWNSTREAM`), and Snowflake schedules and runs the refreshes itself, with no stream to consume, no task to resume and no MERGE to write; a refresh that finds no base-table changes does no warehouse work; `REFRESH_MODE` defaults to AUTO, which picks INCREMENTAL refresh (only changed rows) when the query shape allows and FULL refresh (re-execute the whole query) when it does not, while forcing INCREMENTAL on an incapable query fails at creation; dynamic tables chain, and each table's lag bounds only its own staleness, so end-to-end staleness sums down the chain unless upstream tables use `TARGET_LAG = DOWNSTREAM`; anything procedural — branching quality gates, custom MERGE semantics, side effects — still belongs to Streams+Tasks (Day 65) or a hybrid. Table size, daily change counts, burst pattern, credit figures and refresh runtimes are stated assumptions in `seed.py`, carried over from Day 65 so the two days compare like with like — the credit figures are a model, not a Snowflake quote.

## The ladder

1. **Target lag is a freshness contract** — declare the result and how stale it may be; Snowflake decides when to refresh. Modelled (Day 65 numbers: 10,000,000 orders, changes in 24 hourly bursts): `TARGET_LAG = '5 minutes'` checks 288 times a day but only 24 checks find changes, so 24 refreshes run — 0.8 credits/day on a Small warehouse at the 60-second minimum, worst-case staleness 5 minutes. Day 65's unguarded 5-minute task paid 9.6 credits for the same freshness; the guarded task also paid 0.8, but you built and babysit the guard. One object replaces stream + task + MERGE (3, or 5 in the DAG shape). Caveat: under a continuous trickle every check finds changes — 288 refreshes, 9.6 credits — and the lag itself becomes the cost decision.
2. **Incremental vs full refresh** — incremental processes only changed rows; full re-executes the whole query. Modelled day (160,000 net changes, 24 hourly refreshes): incremental touches 160,000 rows a day, under 6,700 a refresh; full touches 10,000,000 a refresh, 240,000,000 a day — 1,500x the row-touches for the same table. Credits at the stated runtimes (incremental inside the 60-second minimum, full modelled at 10 minutes): 0.8 vs 8.0 credits/day, 10x. The refresh mode is the bill.
3. **AUTO, INCREMENTAL, FULL — who decides** — AUTO inspects the query: filters, joins and aggregates refresh incrementally; non-deterministic functions (`CURRENT_TIMESTAMP`, `RANDOM`) and unsupported constructs fall back to FULL, quietly — nothing fails, the table just re-reads 10,000,000 rows a refresh. Forcing `REFRESH_MODE = INCREMENTAL` on an incapable query fails at creation: loud, immediate, free. Rule: let AUTO choose, then read the chosen mode back before the first bill — or force INCREMENTAL when incremental is the whole point and let creation fail fast instead of the invoice surprising you.
4. **Lag adds up down a chain** — each table's lag bounds only its own staleness against its inputs. Modelled bronze → silver → gold, each `TARGET_LAG = '5 minutes'`: gold can be 15 minutes behind the source (5 + 5 + 5; 7.5 average), every hop legally inside its own contract. `TARGET_LAG = DOWNSTREAM` upstream with 5 minutes on gold schedules the chain backwards from the final bound: 5 minutes end-to-end (2.5 average). The freshness the dashboard feels is the sum, not the setting on the last table.
5. **When Streams+Tasks still win** — a dynamic table is one declarative SELECT: no branching quality gate that holds a publish, no custom MERGE semantics (SCD2 rules you wrote), no alerts or other side effects, no multi-statement order you control. Modelled requirement list (declarative transform, freshness contract, quality gate, custom merge, alert): dynamic table alone covers 2 of 5 with 1 object; Streams+Tasks DAG covers 5 of 5 with 5 objects; the hybrid — dynamic table for the transform, one task for the gate and alert — covers 5 of 5 with 2 objects. Declarative where the job is a query; procedural where the job is a decision.

## Dialect note

The SQL in the post (`CREATE DYNAMIC TABLE ... TARGET_LAG = '5 minutes' WAREHOUSE = ... AS SELECT ...`, `REFRESH_MODE`, `TARGET_LAG = DOWNSTREAM`) is Snowflake spelling, shown for shape, not executed. The refresh-count, touch, credit and lag arithmetic here is a Python/SQLite model of the documented behaviour, not a benchmark: real refresh runtimes, incremental eligibility and credit consumption vary with query shape and configuration — hence modelled numbers, labelled as such.

## Run the tests

```bash
python -m venv .venv && source .venv/bin/activate
pip install pytest
python -m pytest day-66-snowflake-dynamic-tables/tests/ -v
```
