# Day 54/60 · SQL: The median in SQL

Day 54 of the 360-day Data Engineering series (SQL block, Days 31–60).

LinkedIn post: (link goes here once published)

## The ladder

1. **The company median** — sort 13 salaries, take the 7th: $112,000, Carol Davis, 6 below and 6 above. Three forms agree — `LIMIT 1 OFFSET n/2`, `ROW_NUMBER()` keeping row `(n+1)/2`, and the definition itself as a self-join (count below = count above). SQLite has no `MEDIAN()`; the median is a query you build.
2. **The median per department** — the even-count trap. Engineering (5) $112,000, Sales (3) $98,000, Legal (1) $125,000 are odd counts with one middle row. Data (2: $120,000, $160,000) is $140,000 and HR (2: $75,000, $105,000) is $90,000 — the average of the two middle rows. The naive single-middle-row query returns $120,000 and $75,000 instead, silently wrong.
3. **Mean vs median** — mean $124,615.38 vs median $112,000, a $12,615.38 gap caused by one person: Grace Liu's $190,000 is 11.7% of the $1,620,000 payroll. Remove her and the mean falls $5,448.72 to $119,166.67 while the median moves only $1,000, to $111,000. The median describes the typical employee; the mean describes the payroll.
4. **Quartiles, the IQR, and the NULL in the middle** — nearest-rank quartiles P25 $105,000, P50 $112,000, P75 $145,000, so the IQR is $40,000. `NTILE(4)` splits 13 rows 4/3/3/3. Median order amount is $9,000 with the NULL pending quote excluded — count it in `n` and the even-count average gives $8,500 instead. `COUNT(*)` is 8, `COUNT(amount)` is 7.
5. **The portable median** — `PERCENTILE_CONT(0.5)` exists in Postgres/Snowflake, not SQLite; the `ROW_NUMBER` form is the portable equivalent, parameterised by `p` (P90 is $175,000). The distinct trap: the median of the 12 distinct salaries is $116,000 (middle two distinct: $112,000, $120,000), not $112,000 — deduping moves the middle, and the self-join definition returns nothing at all on an even count.

## Run the tests

```bash
python -m venv .venv && source .venv/bin/activate
pip install pytest
python -m pytest day-54-sql-median/tests/ -v
```
