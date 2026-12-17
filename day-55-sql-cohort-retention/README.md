# Day 55/60 · SQL: Cohort retention in pure SQL

Day 55 of the 360-day Data Engineering series (SQL block, Days 31–60).

LinkedIn post: (link goes here once published)

## The ladder

1. **The cohort** — group users by signup month: Dec 4, Jan 10, Feb 8, Mar 6, Apr 5 — 33 users. The cohort size is the denominator of every retention number that follows, and month 0 is 100% by construction: the starting line, not a result.
2. **The retention grid** — retained / cohort size by months since signup. Dec 100/50/0/25%, Jan 100/60/50/40%, Feb 100/50/50%, Mar 100/50%, Apr 100%. Recent cohorts are incomplete, not bad — February's month +3 is May, which has not happened. And retention is not monotonic: December hits zero in February, then one user returns in March.
3. **The denominator trap** — January in April: 4 retained. Correct 4/10 = 40%. Divide by April's 17 actives: 23.5%. Divide by March's 5 survivors: 80% — survivorship dressed as retention. Divide by all 33 users: 12.1%. Same numerator, four answers; only the cohort size is the denominator.
4. **Cohort view vs calendar view** — calendar actives grow 4 → 12 → 14 → 16 → 17 (up 41.7% Jan→Apr) while the January cohort decays 100% → 40%, losing 6 of 10. New signups mask churn in the calendar view; 5 of April's 17 actives signed up that month and have not had the chance to leave.
5. **The date spine** — cohort × offset 0..3 is 20 cells; an inner join returns 13, dropping 6 future cells and the 1 genuine zero (Dec +2) alike. A recursive-CTE spine + LEFT JOIN returns all 20: observable zeros show as 0, future cells stay NULL — not yet observable. COALESCE everything and you fabricate 6 zero-retention months that have not happened.

## Run the tests

```bash
python -m venv .venv && source .venv/bin/activate
pip install pytest
python -m pytest day-55-sql-cohort-retention/tests/ -v
```
