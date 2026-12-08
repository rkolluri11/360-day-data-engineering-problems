# Day 53/60 · SQL: Interview day — classic SQL problems

Day 53 of the 360-day Data Engineering series (SQL block, Days 31–60).

LinkedIn post: (link goes here once published)

## The ladder

1. **Second highest salary** (LeetCode 176) — sort the distinct salaries,
   take the second: Irene Novak, $175,000. The trap is the empty case:
   with one salary, `LIMIT 1 OFFSET 1` returns zero rows; a scalar
   subquery returns one row with NULL.
2. **Nth highest, any N** (LeetCode 177) — `DISTINCT` + `LIMIT 1 OFFSET N-1`.
   The tie trap: Bob Martinez and Henry Wong both earn $110,000, so the
   9th highest is $105,000 (Mia Brown), not $110,000. Only 12 distinct
   salaries, so the 13th highest is NULL.
3. **Top 3 per department** — `DENSE_RANK() OVER (PARTITION BY department
   ORDER BY salary DESC)`, keep rank ≤ 3: 11 rows (Engineering Grace/Alice/
   Carol, Sales Irene/Frank/David, Data Karen/Jack, HR Mia/Leo, Legal
   Nina alone).
4. **ROW_NUMBER vs RANK vs DENSE_RANK** — the $110,000 tie: ROW_NUMBER
   splits it (one 4th, one 5th, order arbitrary), RANK and DENSE_RANK
   both give 4th. Top 4 keeps 4 names under ROW_NUMBER, 5 under
   DENSE_RANK. Company-wide, Mia Brown is RANK 10 but DENSE_RANK 9.
5. **The join trap** — Nina Patel ($125,000, Legal, 5th highest) is
   dropped by INNER JOIN departments (12 rows) and kept by LEFT JOIN
   (13 rows); Operations has no employees at all (mirror trap).
   Portable correlated-subquery version: N=3 → $160,000, Karen White.

## Run the tests

```bash
python -m pytest tests/test_day_53.py -q
```

13 tests, all green. Same seeded company database as Days 35–52
(13 employees, 5 departments, 8 orders).
