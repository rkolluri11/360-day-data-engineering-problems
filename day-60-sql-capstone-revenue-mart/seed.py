"""Shared seed data for Day 60: the same company database as Days 35-59,
plus order_versions, payments, finance_totals and daily_revenue_mart -
the tables a SQL capstone day needs. Day 60 closes the SQL block
(Days 31-60) by building one trustworthy daily revenue mart end to
end: grain and dedupe to the latest version, a join fan-out guard,
late-arriving data inside a restatement window, reconciliation and
quality checks that fail the build, and an idempotent rerun.

The Day 60 seed is deterministic (no random) and small enough to
check by hand: 10 raw order versions for 8 orders, 8 payment rows
(two orders paid in split tender), and finance's own daily totals.
Every number below was checked against SQLite 3.45.1 in a prototype
first:

- Grain + dedupe (problem 1): the mart grain is one row per
  business_date; the raw grain is one row per (order_id, version).
  Summing every completed raw version gives 730 - order 1 counted
  at both 90 and its corrected 100, refunded order 3 counted at
  its old completed 200. Latest version per order, completed only:
  6 orders, 440. The naive sum overstates by 290.
- Fan-out guard (problem 2): orders 1 and 5 were each paid in two
  payments. Joining deduped orders to payments and summing the
  ORDER amount counts those orders twice: 660, not 440.
  Pre-aggregating payments to one row per order before the join
  restores 440, and payments reconcile to orders order by order.
- Late data (problem 3): as of 2026-03-03 the mart totals 290
  (150 + 80 + 60) - order 5 (120, business date Mar 2) has not
  arrived yet. It lands Mar 5, 3 days late, inside the 7-day
  restatement window: Mar 2 restates 80 -> 200, total 410.
  Order 8 (30, business date Mar 1) lands Mar 20, 19 days late,
  outside the window: quarantined and counted (1 order, 30),
  never silently dropped and never silently included.
- Reconciliation + quality (problem 4): finance_totals says
  Mar 1 = 150, Mar 2 = 200, Mar 3 = 60. The built mart matches
  date by date, difference 0, total 410, 5 orders. Tamper with
  finance by 1 and the build refuses to publish (raises, mart
  untouched). Payments pre-aggregated total 440; mart 410; the
  30 gap is exactly the quarantined order - explained, not hidden.
- Idempotent rerun (problem 5): building twice leaves the mart
  byte-identical - 3 rows, 410 - because the build replaces the
  window keyed by business_date instead of appending. A naive
  append rerun would double revenue to 820.

Dialect honesty: ROW_NUMBER() dedupe, julianday() date arithmetic
and INSERT OR REPLACE are the SQLite spellings. Postgres/Snowflake
use QUALIFY or a lateral latest-row join, DATEDIFF/dateadd, and
MERGE INTO ... WHEN MATCHED for the same three ideas. The window
(7 days) and the quarantine rule are policy, not SQL - the SQL
just enforces whatever policy finance agreed.

Shared seed data for Day 59: the same company database as Days 35-58,
plus docs, doc_vectors, query_vector and expected_results - the
tables a text-search-and-vector-similarity day needs. Day 59 is
about finding "close enough" when exact match fails: LIKE, full-text
search, trigram similarity for typos, cosine similarity over stored
embedding components, and a hybrid that proves its recall.

The Day 59 seed is deterministic (no random) and small enough to
check by hand: 8 short docs, each with a 4-dimension embedding
stored one component per row in doc_vectors (SQLite has no native
vector type), one query vector, and a labeled expected set.
Dimensions are illustrative axes - database, streaming, search,
food - with hand-set values, NOT output of a real embedding model;
every claim below is arithmetic on these numbers, verified against
SQLite 3.45.1 (FTS5 available) in a prototype first:

- LIKE (problem 1): '%postgres%' finds docs 1 and 2; the typo
  '%postgress%' finds 0; '%cafe%' misses doc 5 ("Café ...") while
  '%café%' finds it - diacritics are different characters to LIKE.
  '%lag%' finds docs 3 and 4 with no ranking between them.
- Full-text (problem 2): FTS5 MATCH 'postgres' ranks doc 1 above
  doc 2 (bm25 -1.6399 vs -1.2454; lower is better) because doc 1
  mentions postgres more. MATCH 'postgres pooling' narrows to doc 1
  alone. MATCH 'lag' ties docs 3 and 4 at bm25 -1.3442 - a real tie
  that needs a deterministic tie-break (rowid).
- Trigrams (problem 3): query "postgress" vs the two Postgres
  titles: Jaccard 6/26 = 0.2308 each, top of the list, tie broken
  by doc id. Threshold >= 0.2 returns exactly docs {1, 2}.
  "kafkka" finds doc 4 at 2/18 = 0.1111.
- Vectors (problem 4): cosine of the query vector (0.90, 0.10,
  0.30, 0) against all 8 docs ranks doc 6 first (0.9904, "Database
  indexing basics" - no "postgres" anywhere in it), then doc 1
  (0.9753), doc 2 (0.9594), doc 3 (0.9424); doc 5 (café) last at
  0.0822. Meaning, not spelling.
- Hybrid + proof (problem 5): FTS 'postgres' candidates {1, 2}
  re-ranked by cosine: doc 1 (0.9753) before doc 2 (0.9594).
  Against the labeled expected set {1, 2}: LIKE with the typo
  recalls 0/2 = 0.0; trigram >= 0.2 recalls 2/2 = 1.0; hybrid
  recalls 2/2 = 1.0. Deterministic tie-breaks everywhere.

Dialect honesty: FTS5 + bm25() is SQLite's spelling (Postgres:
tsvector/tsquery + ts_rank; Snowflake/BigQuery have their own).
Trigram Jaccard here is hand-rolled SQL; Postgres pg_trgm does it
natively with an index. Cosine over a components table is O(n*d)
brute force - real systems store a vector type and an ANN index
(pgvector HNSW/IVFFlat, Snowflake VECTOR, etc.). The math is the
same; the index is the product.

Shared seed data for Day 58: the same company database as Days 35-57,
plus training_events and customer_features - the two tables a
feature-store day needs. Day 58 is about SQL for feature stores and
point-in-time-correct joins: joining features onto past training
events without leaking the future into the model.

The Day 58 seed is deterministic (no random) and small enough to
check by hand: 8 training events for 3 customers, 8 versions of
one feature (lifetime_spend), each version carrying two clocks -
feature_ts (when the value became true) and ingested_ts (when the
system learned it). Every number below was checked against SQLite
3.45.1 in a prototype first:

- The leakage problem (problem 1): join each event to the customer's
  LATEST feature version and 5 of 8 events get a value from their
  own future. Event 1 (customer 1, 2026-01-10) is taught
  lifetime_spend 900 - the March value; on Jan 10 the true value
  was 100, a 9x overstatement. Naive sum over 8 events: 4,250.
  A plain join on customer_id alone fans out: 8 events become
  24 rows (4+3+1 versions per customer).
- The as-of join (problem 2): latest version with feature_ts <=
  event_ts AND ingested_ts <= event_ts, tie-broken by version_id.
  Values: 100, 500, 450, 900, 200, 275, NULL, 50 - 7 of 8 events
  matched, sum 2,475. The ROW_NUMBER() spelling returns identical
  rows.
- Ties and late corrections (problem 3): customer 1's Feb 1 value
  was first ingested as 500, then corrected to 450 effective Feb 1
  but ingested Feb 3. Event 2 (Feb 2) could only have seen 500; a
  feature_ts-only join hands it the 450 correction from its future.
  Event 3 (Feb 10) correctly gets 450. Customer 2 has two versions
  at the same feature_ts AND ingested_ts (2026-02-15: 260 and 275);
  ORDER BY ... version_id DESC picks 275 deterministically.
- No feature yet / staleness (problem 4): event 7 (customer 3,
  2026-01-05) predates customer 3's first feature (2026-02-10), so
  the as-of join returns NULL - not the future 50. Event 8
  (2026-06-01) matches that same 50, but it is 111 days old; a
  30-day TTL turns it NULL too: 6 of 8 matched, sum 2,425.
- Proving no leakage (problem 5): audit count of joined rows with
  feature_ts > event_ts OR ingested_ts > event_ts is 0 (naive
  latest join: 5). Rows out = 8 = events in, 8 distinct event_ids,
  no fan-out. Checksum SUM(event_id * lifetime_spend) = 9,100 by
  both the correlated-subquery and ROW_NUMBER() spellings.

Shared seed data for Day 57: the same company database as Days 35-56,
plus fact_events - one year of events, 12 months x 1,000 rows =
12,000 rows, the table a partition-pruning day needs. Day 57 is
about partition pruning and clustering: make the database skip
what it does not need to read.

SQLite has no native table partitioning, so this folder models it
two honest ways and says so: (a) one table with a partition-key
column (event_month) plus an index - the plan flips SCAN ->
SEARCH, which is what pruning looks like from the query side;
(b) twelve per-month tables (fact_2025_01 .. fact_2025_12) built
by problem 2 - querying March touches 1 of 12 partitions. In
Postgres/BigQuery/Snowflake the same idea is PARTITION BY
date_trunc('month', event_date) / CLUSTER BY region; the concept
and the proof (rows examined, identical results) carry over.

The Day 57 seed is deterministic (no random): every month has the
same shape - 1,000 rows, regions cycling East/West/North/South
(250 each), customer_id cycling 1..100 (10 rows each), amount
100 + (i*37 mod 900). Every number below was checked against
SQLite 3.45.1 in a prototype first; costs are rows-examined
proxies and EXPLAIN QUERY PLAN strings, never timings:

- The full scan (problem 1): fact_events is 12,000 rows /
  $6,579,600. March 2025 is 1,000 rows / $548,300 - but with no
  index and no partitions, EXPLAIN QUERY PLAN says SCAN
  fact_events: the database reads all 12,000 rows to return
  1,000. Rows examined 12,000, rows returned 1,000 - 11 of every
  12 rows read were thrown away.
- Partition pruning (problem 2): split into 12 monthly partition
  tables; the March query touches 1 partition and examines 1,000
  rows - 91.7% of the table skipped, same 1,000 rows / $548,300
  back. On the single table, an index on event_month flips the
  plan to SEARCH ... (event_month=?). A Q1 range
  (event_month BETWEEN '2025-01' AND '2025-03') touches 3
  partitions / 3,000 rows / $1,644,900.
- Clustering (problem 3): inside March, region = 'East' is 250
  rows / $136,250. Unclustered March partition: SCAN, 1,000 rows
  examined. Clustered by region (WITHOUT ROWID, PRIMARY KEY
  (region, event_id) - SQLite's spelling of CLUSTER BY region):
  SEARCH ... USING PRIMARY KEY (region=?), 250 rows examined -
  97.9% of the original 12,000 skipped. Cluster by customer_id
  instead and the region query is back to SCAN: clustering only
  helps the column you actually filter on (customer_id = 42 is
  10 rows and SEARCHes fine on that layout).
- The pruning killers (problem 4): with the event_month index in
  place, WHERE event_month = '2025-03' SEARCHes. Wrap the column
  in a function - strftime('%Y-%m', event_date) = '2025-03' -
  and the plan is SCAN again (same 1,000 rows, 12,000 examined).
  OR across columns (event_month = '2025-03' OR region = 'East',
  3,750 rows) SCANs. Leading wildcard (region LIKE '%ast',
  3,000 rows) SCANs. And the silent one: event_month = 202503
  (integer, wrong format) SEARCHes happily and returns 0 rows -
  pruned to nothing, wrong answer, no error.
- Proving it (problem 5): count + SUM(amount) + checksum
  SUM(event_id * amount) for March are (1000, 548300,
  1372416000) by full scan, by partition, and by index - three
  paths, one answer; East-in-March is (250, 136250) clustered
  and unclustered. Rows examined: 12,000 -> 1,000 -> 250.
  Reconciliation between the partitioned copy and the source
  returns zero differing months.

Shared seed data for Day 56: the same company database as Days 35-55,
plus the tables an idempotent-pipelines day needs - src_sales and a
corrected re-send of one day (stg_sales_mar02_corrected), a customer
dimension with an update batch (dim_customer, stg_customer_updates),
and a payments source with one late row (src_payments) feeding
mart_payment_daily under an etl_state watermark. Day 56 is about
idempotent SQL pipelines: run the same load twice, get the same
table - MERGE/upsert and insert-overwrite instead of blind INSERT.

The Day 56 seed is deterministic (no random). Every number below
was checked against SQLite in a prototype first:

- The rerun problem (problem 1): src_sales has 9 orders over
  2026-03-01..03 - Mar 1: 3 rows $52,000; Mar 2: 3 rows $20,000;
  Mar 3: 3 rows $26,000; total $98,000. A naive INSERT INTO ...
  SELECT run twice lands 18 rows / $196,000: the table doubled,
  the source did not change. Idempotent means the second run is a
  no-op.
- Insert-overwrite (problem 2): the corrected Mar 2 batch
  (stg_sales_mar02_corrected) has 4 rows / $24,500 - Frank's order
  corrected $5,000 -> $5,500 and one late David order of $4,000.
  DELETE the Mar 2 slice, INSERT the batch: fact goes 9 rows /
  $98,000 -> 10 rows / $102,500, Mar 1 ($52,000) and Mar 3
  ($26,000) untouched. Run the same overwrite again: still 10
  rows / $102,500.
- MERGE/upsert (problem 3): dim_customer starts with 5 customers.
  stg_customer_updates has 6 rows but only 5 distinct keys - Frank
  (id 2) appears twice, Houston at 2026-03-04 and the older Dallas
  at 2026-03-03. Dedupe to the newest row per key, then upsert:
  2 matched-and-changed (Frank -> Houston, Irene -> churned), 1
  matched-unchanged (Carol), 2 inserted (Henry, Maya) - dim goes
  5 -> 7 rows. Rerun: still 7, same contents. SQLite has no
  MERGE; INSERT ... ON CONFLICT DO UPDATE is its spelling of the
  same pattern.
- Watermark + late data (problem 4): src_payments has 6 rows.
  Loaded as of 2026-03-03, mart_payment_daily reads Mar 1 $30,000,
  Mar 2 $15,000, Mar 3 $20,000 - $65,000 total, watermark
  2026-03-03. A $3,000 payment dated Mar 2 arrives Mar 5.
  Reloading the Mar 1-3 window (delete-then-insert per date)
  picks it up: Mar 2 $18,000, total $68,000, watermark advances
  to 2026-03-05 only after the load succeeds. Reload again:
  still $68,000. A failed load leaves mart and watermark
  untouched.
- Proving it (problem 5): count + SUM(amount) + a weighted
  checksum SUM(order_id * amount) are identical after one run
  and after two, and a per-date source-vs-target reconciliation
  returns zero differing dates. The naive double-insert fails
  all three checks: 18 rows, $196,000, checksum doubled.

Shared seed data for Day 55: the same company database as Days 35-54,
plus app_users and user_activity for cohort retention.

The cohort seed is deterministic (no random): 33 users in 5 signup
cohorts, 63 activity rows (one row per user per active month), data
through 2026-04. Retained users are nested (the first k of the
cohort), with one deliberate resurrection: the December cohort drops
to zero in February, then one user returns in March. Every number
below was checked against SQLite 3.45.1 in a prototype first:

- Cohorts (problem 1): 2025-12 has 4 users, 2026-01 has 10,
  2026-02 has 8, 2026-03 has 6, 2026-04 has 5 - 33 users total.
  Month 0 retention is 100% for every cohort by construction:
  everyone is active in their signup month.
- The retention grid (problem 2), retained / cohort size:
  Dec 4/4, 2/4, 0/4, 1/4 = 100%, 50%, 0%, 25% (and 1/4 again at
  month +4, April). Jan 10/10, 6/10, 5/10, 4/10 = 100%, 60%, 50%,
  40%. Feb 8/8, 4/8, 4/8 = 100%, 50%, 50% - month +3 is May,
  which has not happened yet. Mar 6/6, 3/6 = 100%, 50%. Apr 5/5 =
  100%, nothing else observable. Recent cohorts are incomplete,
  not bad: their later cells do not exist yet.
- The denominator trap (problem 3): January cohort in April, 4
  retained. Correct: 4/10 = 40%. Divide by April's 17 active
  users instead: 23.5%. Divide by the 5 who were active in March
  (last month's survivors): 80% - survivorship dressed as
  retention. Divide by all 33 users ever: 12.1%. Same numerator,
  four answers; only the cohort size is the denominator.
- Cohort view vs calendar view (problem 4): calendar active users
  grow every month - Dec 4, Jan 12, Feb 14, Mar 16, Apr 17, up
  41.7% from January to April - while the January cohort decays
  100% -> 60% -> 50% -> 40%, losing 6 of its 10 people. New
  signups mask churn in the calendar view; the cohort view cannot
  be flattered by growth.
- The spine (problem 5): cohort x offset (0..3) is 20 cells. 14
  are observable (cell month <= 2026-04), 6 are in the future
  (Feb +3, Mar +2/+3, Apr +1/+2/+3). A plain inner join returns
  only 13 rows: it drops the 6 future cells AND the one genuine
  zero (Dec +2, February, nobody came back). A date spine +
  LEFT JOIN returns all 20, so the zero shows as 0 and the future
  cells show as NULL - not yet observable. COALESCE everything
  to 0 and you fabricate 6 zero-retention months that simply
  have not happened.

Shared seed data for Day 54: the same company database as Days 35-53,
unchanged - the seed is Day 53's seed verbatim (orders 8 rows $81,000
with order 7 NULL, employees 13, departments 5 rows - Engineering,
Sales, Data, HR, Operations - crm_contacts 8 rows / 4 distinct
emails, page_views 10,000 rows, online_orders 4 rows $57,000,
store_orders 4 rows $29,000). Day 54 adds nothing to the seed: the
median day runs against the employees and orders tables as they are.
Every number below was checked against SQLite 3.45.1 in a prototype
first:

- The median (problems 1, 3, 5): 13 salaries sorted - 75000, 95000,
  98000, 105000, 110000, 110000, 112000, 120000, 125000, 145000,
  160000, 175000, 190000. The 7th is $112,000 - Carol Davis, with
  6 below and 6 above. The mean is $124,615.38, $12,615.38 above
  the median: Grace Liu's $190,000 (11.7% of the $1,620,000
  payroll) pulls the mean up. Drop Grace and the mean falls to
  $119,166.67 while the median barely moves, to $111,000 (the
  average of the two middle salaries, $110,000 and $112,000).
  The median of the 12 DISTINCT salaries is $116,000 - the
  average of the two middle distinct values, $112,000 and
  $120,000 - not $112,000: deduping changes the middle.
- Median per department (problem 2): Engineering (5 salaries)
  $112,000, Sales (3) $98,000, Legal (1) $125,000 - all odd
  counts, one middle row. Data (2: $120,000, $160,000) $140,000
  and HR (2: $75,000, $105,000) $90,000 - even counts, the
  median is the average of the two middle rows. A naive
  single-middle-row query returns $120,000 for Data and $75,000
  for HR instead.
- Quartiles and the order amounts (problem 4): nearest-rank
  quartiles are P25 $105,000, P50 $112,000, P75 $145,000, so the
  IQR is $40,000. NTILE(4) splits 13 rows 4/3/3/3: Q1 $75,000-
  $105,000, Q2 $110,000-$112,000, Q3 $120,000-$145,000, Q4
  $160,000-$190,000. Order amounts, NULL excluded, are 7 values
  - 5000, 7000, 8000, 9000, 12000, 15000, 25000 - median $9,000.
  Count the NULL row in n and the even-count average of the two
  middle rows gives $8,500 instead: COUNT(*) is 8, COUNT(amount)
  is 7.

Shared seed data for Day 53: the same company database as Days 35-52,
unchanged - the seed is Day 52's seed verbatim (orders 8 rows $81,000
with order 7 NULL, employees 13, departments 5 rows - Engineering,
Sales, Data, HR, Operations - crm_contacts 8 rows / 4 distinct
emails, page_views 10,000 rows, online_orders 4 rows $57,000,
store_orders 4 rows $29,000). Day 53 adds nothing to the seed: the
interview day runs against the employees table as it is. Every
number below was checked against SQLite 3.45.1 in a prototype
first:

- Salaries (problems 1-2): 13 employees, 12 distinct salaries -
  190,000 down to 75,000. Sorted distinct: 190000, 175000, 160000,
  145000, 125000, 120000, 112000, 110000, 105000, 98000, 95000,
  75000. 2nd highest is $175,000 (Irene Novak). Nth highest:
  N=1 190000, N=3 160000 (Karen White), N=9 105000 (Mia Brown),
  N=12 75000, N=13 NULL (only 12 distinct). Without DISTINCT the
  9th raw row is $110,000 - the tie, counted twice. On a
  one-salary table LIMIT 1 OFFSET 1 returns zero rows, while the
  scalar-subquery form returns one row with NULL.
- Top 3 per department (problem 3): DENSE_RANK() <= 3 gives 11
  rows - Engineering Grace/Alice/Carol, Sales Irene/Frank/David,
  Data Karen/Jack, HR Mia/Leo, Legal Nina alone.
- Ranking functions (problem 4): the $110,000 tie in Engineering
  (Bob Martinez, Henry Wong). ROW_NUMBER splits it - one gets
  4th, the other 5th (which is which is arbitrary) - while RANK
  and DENSE_RANK give both 4th. Top 4 in Engineering: ROW_NUMBER
  keeps 4 names, DENSE_RANK keeps 5. Company-wide the functions
  diverge after the tie: Mia Brown is RANK 10, DENSE_RANK 9.
  Nina Patel is 5th overall under both.
- The join trap (problem 5): INNER JOIN employees to departments
  returns 12 rows - Nina Patel (Legal, $125,000, 5th highest) is
  dropped because departments has no Legal row. LEFT JOIN keeps
  all 13. The top-3 list built on the INNER JOIN has 10 names,
  not 11. Operations is the mirror trap: a department with no
  employees at all. Portable correlated-subquery Nth highest:
  N=3 -> $160,000, Karen White.

Shared seed data for Day 52: the same company database as Days 35-51,
unchanged - the seed is Day 51's seed verbatim (orders 8 rows $81,000
with order 7 NULL, employees 13, crm_contacts 8 rows / 4 distinct
emails, page_views 10,000 rows, online_orders 4 rows $57,000,
store_orders 4 rows $29,000). Day 52 adds nothing to the seed: a
data-quality check is a query that returns PASS or FAIL, run against
the tables as they are. Every number below was checked against
SQLite 3.45.1 in a prototype first:

- Counts and NULLs (problem 1): COUNT(*) on orders is 8,
  COUNT(amount) is 7 - one row is a NULL pending quote, 1 in 8,
  12.5%. COUNT(*) counts rows, COUNT(amount) counts values. The
  NULL is legitimate, so the check watches the rate, not the row:
  PASS at a 20% threshold, FAIL at 10%.
- Orphans (problem 2): every order's employee_id exists in
  employees (0 orphans) and every assignment's employee and
  project exist (0 and 0). Employees to departments: 1 orphan -
  Nina Patel sits in Legal, and departments has no Legal row.
  The join did not fail; the dimension is missing.
- Duplicates (problem 3): crm_contacts holds 8 rows but only 4
  distinct emails - David Kim 3 times, Frank Lopez twice, Irene
  Novak twice, Grace Liu once. Half the table is a repeat. Orders
  has 0 duplicate order_ids. Same check, two answers.
- Ranges and distributions (problem 4): page_views holds 10,000
  rows - 500 users at exactly 20 rows each, 2,000 per page,
  3,333 purchases (33.33%), duration_ms 100 to 4,999, 0 NULLs,
  0 outside 0..10,000 ms. Orders amounts run $5,000 to $25,000,
  none zero or negative.
- Reconciliation (problem 5): online_orders plus store_orders is
  8 rows, $86,000. Orders is 8 rows, $81,000. Counts match;
  totals differ by $5,000. The suspect: Frank Lopez, $5,000,
  2026-02-02 - in both files. UNION ALL counts it twice
  (8 rows); UNION counts it once (7). SQL flags it; a human
  decides it.

Shared seed data for Day 51: the same company database as Days 35-50,
unchanged - the seed is Day 50's seed verbatim (orders 8 rows $81,000
with order 7 NULL, employees 13, accounts David 5,000 / Frank 3,000 /
Irene 8,000 with CHECK 0..10,000, transfer_log starts empty, autocommit
connections). Day 51 adds nothing to the seed: the view, the audit
table and the triggers are created by the problems themselves.

Day 51 is about views, stored procedures and triggers. Every number
below was checked against SQLite 3.45.1 in a prototype first:

- View seller_region_sales (orders JOIN employees, GROUP BY seller,
  region): 6 rows, SUM(total) $81,000. David East 2/$20,000, David
  West 1/NULL (order 7 is the pending quote - COUNT counts the row,
  SUM ignores the NULL), Frank East 1/$9,000, Frank West 2/$20,000,
  Irene East 1/$25,000, Irene West 1/$7,000.
- Freshness: INSERT order 9 (David, East, $11,000, 2026-03-05) and
  the view moves - David East 3/$31,000, total $92,000. Calling the
  view as a function fails: OperationalError 'no such function:
  seller_region_sales'. Filter with WHERE instead.
- Procedures: SQLite has none - CREATE PROCEDURE fails with
  OperationalError 'near "PROCEDURE": syntax error'. The honest
  SQLite equivalent is Day 50's transfer as one Python function
  wrapping BEGIN/COMMIT: Irene -> David $2,000 commits (David
  $7,000, Irene $6,000, one log row); the $8,000 overdraft fails
  the CHECK and rolls back.
- Audit trigger: AFTER INSERT ON orders logging to order_audit
  (starts empty). INSERT order 10 -> 1 audit row. One two-row
  INSERT -> 3 rows (the trigger fires once per row). An UPDATE
  and a DELETE leave it at 3 - INSERT only, exactly as written.
- Guardrails: PRAGMA recursive_triggers is 0 (OFF) by default. A
  self-logging trigger on order_audit fires exactly once: 1 order
  insert -> 2 audit rows ('INSERT' + 'SELF-LOG'), not forever.

Shared seed data for Day 50: the same company database as Days 35-49,
plus the two tables a transactions day needs - and one deliberate
change to how connections behave.

Day 50 is about transactions and isolation levels: ACID, BEGIN /
COMMIT / ROLLBACK, isolation levels and locking. Two things are new:

- accounts: (account_id, holder, balance) with
  CHECK (balance >= 0 AND balance <= 10000) - a per-account floor
  and cap. The floor makes an overdraft debit fail; the cap makes
  an over-large credit fail. Both failures are what the problems
  roll back from. Seeded: David Kim 5,000, Frank Lopez 3,000,
  Irene Novak 8,000 - $16,000 total, and every transfer in this
  day must conserve it (except the naive autocommit demo, where
  money genuinely vanishes - that is the point).
- transfer_log: starts EMPTY; each transfer writes one row
  ('completed' or 'failed') inside the same transaction as the
  money movement, so the log and the balances can never disagree.

- AUTOCOMMIT connections: create_company_db now returns connections
  with isolation_level=None, so every statement commits immediately
  UNLESS the problem code wraps it in an explicit BEGIN ... COMMIT.
  That is how production drivers behave, and it is what makes the
  naive no-transaction transfer actually lose money instead of
  being rescued by an implicit transaction. Every problem in this
  day controls its transactions explicitly.

- create_company_db_file(path): the same seeded database on disk,
  for the two-connection problems (dirty reads, locking) - two
  connections cannot share an in-memory database.

Every number below was checked against SQLite 3.45.1 in a prototype
before the problems were written:

- Atomic transfer (problem 1): Irene -> David $2,000 commits:
  balances {David 7,000, Frank 3,000, Irene 6,000}, one 'completed'
  log row. Overdraft transfer David -> Frank $8,000 returns False:
  balances unchanged, no new log row. Naive autocommit transfer
  Irene -> David $6,000 on a fresh db: debit commits (Irene
  $2,000), credit fails the cap (David would be $11,000) with
  IntegrityError - $6,000 vanishes, total $16,000 -> $10,000.
- Payroll (problem 2): three $1,000 credits commit together
  ({6,000, 4,000, 9,000}, 3 log rows); a payroll whose third leg
  breaks the cap rolls back entirely - balances and log unchanged.
- Savepoints (problem 3): +1,000 David, savepoint, +6,000 David
  fails -> ROLLBACK TO savepoint, +1,000 Frank, COMMIT: final
  {6,000, 4,000, 8,000}.
- Isolation (problem 4): WAL snapshot - a reader inside one
  transaction sees 8,000 twice while a writer commits 9,000 in
  between, then 9,000 after its own COMMIT. Shared-cache dirty
  read - a default reader raises OperationalError 'database table
  is locked', a read_uncommitted reader sees the uncommitted
  9,000; after ROLLBACK both see 8,000.
- Locking (problem 5): BEGIN IMMEDIATE holds the write lock; a
  timeout=0 writer raises OperationalError 'database is locked';
  after COMMIT a timeout=5 retry succeeds (David 5,101).

Day 49 is about reading EXPLAIN QUERY PLAN and using indexes. On the
8-row `orders` table SQLite scans everything no matter what - a scan
of 8 rows is cheaper than any index lookup. Real plans need volume,
so the new table is:

- page_views: 10,000 rows, generated deterministically (no random):
  id 1..10000, user_id cycles 1..500 (exactly 20 rows per user),
  page cycles home/pricing/checkout/docs/blog (2,000 each),
  country cycles US/GB/DE/IN/BR (2,000 each), event_type cycles
  view/click/purchase (purchase 3,333), viewed_at spread over
  Feb 2026, duration_ms a deterministic 100..4999 spread.

Every plan string and every count below was checked against SQLite
3.45.1 with NO ANALYZE run - the planner picks the index on its
own for selective equalities, and refuses it exactly where the
day's traps say it should:

- No index, `WHERE user_id = 42` (20 rows): ['SCAN page_views'].
- Index on (user_id): ['SEARCH page_views USING INDEX
  idx_page_views_user (user_id=?)'].
- Index on (user_id, page), `user_id = 1 AND page = 'home'`
  (20 rows): ['SEARCH page_views USING INDEX
  idx_page_views_user_page (user_id=? AND page=?)']; the same
  index with `page = 'home'` alone (2,000 rows): ['SCAN
  page_views'] - leftmost column missing, no skip-scan (500
  distinct users is far too many to dive).
- Index on (user_id, duration_ms), `SELECT duration_ms ... WHERE
  user_id = 42`: ['SEARCH page_views USING COVERING INDEX
  idx_page_views_cover (user_id=?)']; `SELECT *` with the same
  index: ['SEARCH page_views USING INDEX idx_page_views_cover
  (user_id=?)'] - the star breaks the cover.
- Index on (page), `page LIKE '%check%'` (2,000 rows): ['SCAN
  page_views']; even `page LIKE 'check%'` scans - LIKE is
  case-insensitive by default, so a plain B-tree index cannot
  serve it (fix: an index on page COLLATE NOCASE, or GLOB).
- Index on (country), `UPPER(country) = 'US'` (2,000 rows):
  ['SCAN page_views'] - a function on the indexed column hides
  the value from the B-tree; plain `country = 'US'` with the
  same index: ['SEARCH page_views USING INDEX
  idx_page_views_country (country=?)'].

Shared seed data for Day 48: the same company database as Days 35-47,
plus one event stream and the two tables an incremental model needs.

Day 48 is about incremental models and watermarking. A full rebuild
re-reads everything; an incremental load reads only what is new since
the watermark - the MAX(event_ts) of the last successful load. The
trap is late data: an event whose event_ts is before the watermark
but which arrived after the load ran. The new tables are:

- order_events: 10 rows, the same 8 orders plus two more, as
  timestamped events with an arrival time. Event 9 is the late row:
  event_ts 2026-02-11 08:00, arrived_at 2026-02-15 07:30 - its
  event time is before load 1's watermark, but it arrived after
  load 1 ran.
- load_state: starts EMPTY; each load writes the model's watermark.
- mart_daily_sales: starts EMPTY; loads fill it, keyed by
  (sale_date, seller).

Every number below was checked against SQLite:

- Full rebuild (group by DATE(event_ts), seller): 10 rows, $102,000.
- Load 1 (arrived_at <= '2026-02-12 18:00'): 6 events, $72,000;
  watermark = MAX(event_ts) = '2026-02-12 13:30'.
- Naive load 2 (event_ts > watermark, arrived by '2026-02-18 18:00'):
  3 events, $26,000 (Feb 14 Frank $9,000; Feb 16 David $11,000;
  Feb 18 Irene $6,000). Mart after loads 1+2: 9 rows, $98,000 -
  event 9 ($4,000) is missing, so the mart is $4,000 short of the
  $102,000 source total.
- Lookback 3 days (event_ts > datetime(watermark, '-3 days') =
  '2026-02-09 13:30'): 6 events, $42,000 (events 5, 6, 7, 8, 9,
  10). Delete the mart window sale_date >= '2026-02-09' and
  re-insert the window: mart 10 rows, $102,000; running the
  window twice gives the same mart (idempotent). Watermark
  advances to '2026-02-18 15:45'.

``create_company_db`` returns a fresh in-memory connection per call,
so tests stay independent.
"""

from __future__ import annotations

import sqlite3

DEPARTMENTS = [
    # (dept_name, location, budget)
    ("Engineering", "San Francisco", 5000000),
    ("Sales", "New York", 3000000),
    ("Data", "Austin", 2500000),
    ("HR", "Remote", 1000000),
    ("Operations", "Chicago", 2000000),
]

EMPLOYEES = [
    # (id, name, department, title, salary, manager_id)
    (1, "Grace Liu", "Engineering", "VP Engineering", 190000, None),
    (2, "Alice Chen", "Engineering", "Senior Data Engineer", 145000, 1),
    (3, "Bob Martinez", "Engineering", "Data Engineer", 110000, 1),
    (4, "Carol Davis", "Engineering", "Data Engineer", 112000, 1),
    (5, "Henry Wong", "Engineering", "Data Engineer", 110000, 1),
    (6, "David Kim", "Sales", "Account Executive", 95000, 8),
    (7, "Frank Lopez", "Sales", "Account Executive", 98000, 8),
    (8, "Irene Novak", "Sales", "VP Sales", 175000, None),
    (9, "Jack Thompson", "Data", "Analytics Engineer", 120000, 10),
    (10, "Karen White", "Data", "Head of Data", 160000, None),
    (11, "Leo Garcia", "HR", "Recruiter", 75000, 12),
    (12, "Mia Brown", "HR", "HR Manager", 105000, None),
    (13, "Nina Patel", "Legal", "Counsel", 125000, None),
]

PROJECTS = [
    # (project_id, project_name, status)
    (1, "Apollo", "active"),
    (2, "Beacon", "active"),
    (3, "Cypress", "completed"),
    (4, "Delta", "planning"),
]

ASSIGNMENTS = [
    # (employee_id, project_id, hours)
    (2, 1, 20),  # Alice -> Apollo
    (2, 2, 15),  # Alice -> Beacon
    (3, 1, 10),  # Bob -> Apollo
    (4, 1, 5),  # Carol -> Apollo
    (4, 3, 8),  # Carol -> Cypress
    (1, 2, 12),  # Grace -> Beacon
    (9, 3, 20),  # Jack -> Cypress
    (6, 2, 6),  # David -> Beacon
]

PROJECT_TAGS = [
    # (project_id, tag)
    (1, "ml"),
    (1, "realtime"),  # Apollo has TWO tags -> fanout doubling
    (2, "streaming"),
    (3, "batch"),
]

ORDERS = [
    # (order_id, employee_id, region, amount, order_date)
    # amount NULL on order 7: a pending quote, not a zero sale.
    (1, 6, "East", 12000, "2026-01-05"),  # David
    (2, 6, "East", 8000, "2026-01-12"),  # David
    (3, 7, "West", 15000, "2026-01-20"),  # Frank
    (4, 7, "West", 5000, "2026-02-02"),  # Frank
    (5, 8, "East", 25000, "2026-02-10"),  # Irene
    (6, 8, "West", 7000, "2026-02-15"),  # Irene
    (7, 6, "West", None, "2026-02-20"),  # David, pending quote
    (8, 7, "East", 9000, "2026-03-01"),  # Frank
]


SCORES = [
    # (name, score_text) — scores stored as TEXT on purpose.
    ("Priya", "9"),
    ("Quinn", "10"),
    ("Rosa", "100"),
    ("Sam", "20"),
    ("Tara", "7"),
]

STAGED_ORDERS = [
    # (order_id, amount_text) — the Day 38 orders, amounts as TEXT.
    (1, "12000"),
    (2, "8000"),
    (3, "15000"),
    (4, "5000"),
    (5, "25000"),
    (6, "7000"),
    (7, None),  # David, pending quote — still NULL
    (8, "9000"),
]

EMPLOYEE_REFS = [
    # (id_text, code) — plain text ids next to zero-padded HR codes.
    (str(i), f"{i:03d}")
    for i in range(1, 14)
]

RAW_AMOUNTS = [
    # (raw_text,) — dirty strings a CAST has to chew on.
    ("12000",),
    ("12,500",),
    ("12.9",),
    ("abc",),
    ("",),
]

STAGED_RAW = [
    # (order_id, customer_raw, amount_text, date_text, region_raw)
    # The same 8 orders as `orders`, loaded dirty: spaces, mixed case,
    # commas, a dollar sign, an 'N/A' sentinel, three date formats.
    (1, "  David Kim ", "12,000", "2026-01-05", "east "),
    (2, "david kim", "8000", "01/12/2026", "EAST"),
    (3, "Frank Lopez", "15,000", "Jan 20, 2026", "west"),
    (4, "FRANK LOPEZ ", "5,000", "2026-02-02", " West"),
    (5, "Irene Novak", "$25,000", "02/10/2026", "EAST"),
    (6, "irene novak", "7000", "Feb 15, 2026", "west "),
    (7, "David Kim", "N/A", "2026-02-20", "WEST"),
    (8, "Frank Lopez", "9,000", "03/01/2026", "east"),
]

NEWSLETTER = [
    # (email,) — newsletter signups.
    ("alice@acme.example",),
    ("bob@acme.example",),
    ("carol@acme.example",),
    ("david@acme.example",),
    ("grace@acme.example",),
]

WEBINAR = [
    # (email,) — webinar registrations; 3 overlap with newsletter.
    ("carol@acme.example",),
    ("david@acme.example",),
    ("frank@acme.example",),
    ("grace@acme.example",),
    ("henry@acme.example",),
]

UNSUBSCRIBED = [
    # (email,) — opted out; both are in the newsletter/webinar overlap.
    ("david@acme.example",),
    ("grace@acme.example",),
]

ONLINE_ORDERS = [
    # (customer, amount, order_date) — 4 rows, $57,000.
    ("David Kim", 12000, "2026-01-05"),
    ("Frank Lopez", 15000, "2026-01-20"),
    ("Irene Novak", 25000, "2026-02-10"),
    ("Frank Lopez", 5000, "2026-02-02"),
]

STORE_ORDERS = [
    # (customer, amount, order_date) — 4 rows, $29,000. Frank Lopez
    # bought $5,000 of product on 2026-02-02 in store AND online:
    # two real purchases, one identical-looking row.
    ("Frank Lopez", 5000, "2026-02-02"),
    ("David Kim", 8000, "2026-01-12"),
    ("Irene Novak", 7000, "2026-02-15"),
    ("Frank Lopez", 9000, "2026-03-01"),
]

COMPONENTS = [
    # (parent, child, qty_per_parent, unit_cost) - unit_cost is
    # NULL for assemblies (their cost is the sum of their children)
    # and set for leaf parts only.
    ("Laptop", "Screen", 1, None),
    ("Laptop", "Keyboard", 1, None),
    ("Laptop", "Memory", 2, None),
    ("Laptop", "Battery", 1, None),
    ("Laptop", "Chassis", 1, None),
    ("Screen", "Glass", 1, 40.0),
    ("Screen", "Backlight", 2, 5.0),
    ("Keyboard", "Keycap", 60, 0.5),
    ("Memory", "Chip", 8, 6.0),
    ("Battery", "Cell", 4, 8.0),
    ("Chassis", "Screw", 12, 0.1),
]

MONTHLY_WIDE = [
    # (name, jan, feb, mar) - the pivoted seller x month shape,
    # NULL where a seller had no priced sale that month.
    ("David Kim", 20000, None, None),
    ("Frank Lopez", 15000, 5000, 9000),
    ("Irene Novak", None, 32000, None),
]
CRM_CONTACTS = [
    # (id, name, email, source, created) - the messy CRM import.
    # David 3x, Frank 2x, Irene 2x, Grace 1x: 8 rows, 4 people.
    (1, "David Kim", "david@acme.example", "web", "2026-01-05"),
    (2, "David Kim", "david@acme.example", "import", "2026-01-06"),
    (3, "Frank Lopez", "frank@acme.example", "web", "2026-01-05"),
    (4, "Frank Lopez", "frank@acme.example", "import", "2026-01-07"),
    (5, "Irene Novak", "irene@acme.example", "web", "2026-01-05"),
    (6, "Irene Novak", "irene@acme.example", "web", "2026-01-05"),
    (7, "David Kim", "david@acme.example", "referral", "2026-01-08"),
    (8, "Grace Liu", "grace@acme.example", "web", "2026-01-05"),
]





DIM_EMPLOYEE_SCD = [
    # (employee_id, name, department, region, salary, previous_region,
    #  valid_from, valid_to, is_current) - all current on 2026-01-01.
    (6, "David Kim", "Sales", "East", 95000, None, "2026-01-01", "9999-12-31", 1),
    (7, "Frank Lopez", "Sales", "West", 98000, None, "2026-01-01", "9999-12-31", 1),
    (8, "Irene Novak", "Sales", "East", 175000, None, "2026-01-01", "9999-12-31", 1),
]

STG_EMPLOYEE_CHANGES = [
    # (employee_id, name, department, region, salary, change_type,
    #  effective_date) - the 2026-03-01 batch: David Type 1, Frank
    #  Type 2, Irene Type 3, Grace new. Grace is VP Engineering in
    #  San Francisco, so region West.
    (6, "David Kim", "Sales", "East", 96000, "type1", "2026-03-01"),
    (7, "Frank Lopez", "Data", "West", 115000, "type2", "2026-03-01"),
    (8, "Irene Novak", "Sales", "West", 175000, "type3", "2026-03-01"),
    (1, "Grace Liu", "Engineering", "West", 190000, "new", "2026-03-01"),
]

ORDER_EVENTS = [
    # (event_id, seller, region, amount, event_ts, arrived_at)
    # The same 8 orders as `orders` (new amounts for the two extra
    # events), as timestamped events. Event 9 is the LATE row: its
    # event time (2026-02-11 08:00) is before load 1's watermark,
    # but it arrived (2026-02-15 07:30) after load 1 ran.
    (1, "David Kim", "East", 12000, "2026-02-01 09:12", "2026-02-01 09:15"),
    (2, "Frank Lopez", "West", 15000, "2026-02-03 14:40", "2026-02-03 14:42"),
    (3, "Irene Novak", "East", 25000, "2026-02-05 11:05", "2026-02-05 11:06"),
    (4, "David Kim", "East", 8000, "2026-02-08 16:20", "2026-02-08 16:21"),
    (5, "Frank Lopez", "West", 5000, "2026-02-10 10:00", "2026-02-10 10:01"),
    (6, "Irene Novak", "West", 7000, "2026-02-12 13:30", "2026-02-12 13:31"),
    (7, "Frank Lopez", "East", 9000, "2026-02-14 09:00", "2026-02-14 09:02"),
    (8, "David Kim", "West", 11000, "2026-02-16 12:00", "2026-02-16 12:01"),
    (9, "David Kim", "East", 4000, "2026-02-11 08:00", "2026-02-15 07:30"),
    (10, "Irene Novak", "East", 6000, "2026-02-18 15:45", "2026-02-18 15:46"),
]

# Day 49: the big table. Deterministic cycles, no random, so every
# count is exact: 500 users x 20 rows, 5 pages x 2,000, 5 countries
# x 2,000, 3 event types (purchase 3,333).
PAGES = ["home", "pricing", "checkout", "docs", "blog"]
COUNTRIES = ["US", "GB", "DE", "IN", "BR"]
EVENT_TYPES = ["view", "click", "purchase"]


def page_view_rows(n: int = 10000) -> list[tuple]:
    """The 10,000 page_views rows: id, user_id, page, country,
    event_type, viewed_at, duration_ms."""
    return [
        (
            i,
            ((i - 1) % 500) + 1,
            PAGES[(i - 1) % 5],
            COUNTRIES[(i - 1) % 5],
            EVENT_TYPES[(i - 1) % 3],
            f"2026-02-{((i - 1) % 28) + 1:02d} {((i - 1) % 24):02d}:00:00",
            100 + ((i * 37) % 4900),
        )
        for i in range(1, n + 1)
    ]


ACCOUNTS = [
    # (account_id, holder, balance) - floor 0, cap 10,000 (see CHECK).
    (1, "David Kim", 5000),
    (2, "Frank Lopez", 3000),
    (3, "Irene Novak", 8000),
]



# Day 55: cohort retention. (cohort_month, size, retained per offset
# 0,1,2,...) - retained users are the first k of the cohort each
# month. December is the resurrection cohort: 4 -> 2 -> 0 -> 1 -> 1.
COHORTS = [
    ("2025-12", 4, [4, 2, 0, 1, 1]),
    ("2026-01", 10, [10, 6, 5, 4]),
    ("2026-02", 8, [8, 4, 4]),
    ("2026-03", 6, [6, 3]),
    ("2026-04", 5, [5]),
]


def _add_months(year_month: str, k: int) -> str:
    year, month = map(int, year_month.split("-"))
    total = year * 12 + (month - 1) + k
    return f"{total // 12:04d}-{total % 12 + 1:02d}"


def cohort_rows() -> tuple[list[tuple], list[tuple]]:
    """The app_users and user_activity rows: 33 users, 63 activity
    rows (one per user per active month), data through 2026-04."""
    users: list[tuple] = []
    activity: list[tuple] = []
    next_id = 1
    for cohort_month, size, retained in COHORTS:
        ids = list(range(next_id, next_id + size))
        next_id += size
        for i, user_id in enumerate(ids):
            users.append((user_id, f"{cohort_month}-{i % 28 + 1:02d}"))
        for offset, k in enumerate(retained):
            activity_month = _add_months(cohort_month, offset)
            for j, user_id in enumerate(ids[:k]):
                activity.append(
                    (user_id, f"{activity_month}-{(j * 3) % 28 + 1:02d}")
                )
    return users, activity


APP_USERS, USER_ACTIVITY = cohort_rows()

# Day 56: idempotent pipelines. src_sales is the source extract;
# stg_sales_mar02_corrected is the same Mar 2 slice re-sent with a
# correction (Frank 5000 -> 5500) and one late order (id 10).
SRC_SALES = [
    # (order_id, sale_date, seller, amount)
    (1, "2026-03-01", "David Kim", 12000),
    (2, "2026-03-01", "Frank Lopez", 15000),
    (3, "2026-03-01", "Irene Novak", 25000),
    (4, "2026-03-02", "David Kim", 8000),
    (5, "2026-03-02", "Frank Lopez", 5000),
    (6, "2026-03-02", "Irene Novak", 7000),
    (7, "2026-03-03", "Frank Lopez", 9000),
    (8, "2026-03-03", "David Kim", 11000),
    (9, "2026-03-03", "Irene Novak", 6000),
]

STG_SALES_MAR02_CORRECTED = [
    (4, "2026-03-02", "David Kim", 8000),
    (5, "2026-03-02", "Frank Lopez", 5500),   # corrected amount
    (6, "2026-03-02", "Irene Novak", 7000),
    (10, "2026-03-02", "David Kim", 4000),    # late order
]

DIM_CUSTOMER = [
    # (customer_id, name, city, status)
    (1, "David Kim", "Austin", "active"),
    (2, "Frank Lopez", "Dallas", "active"),
    (3, "Irene Novak", "Seattle", "active"),
    (4, "Carol Davis", "Denver", "active"),
    (5, "Grace Liu", "Chicago", "churned"),
]

STG_CUSTOMER_UPDATES = [
    # (customer_id, name, city, status, updated_at)
    (2, "Frank Lopez", "Houston", "active", "2026-03-04"),   # moved
    (2, "Frank Lopez", "Dallas", "active", "2026-03-03"),    # older dup
    (3, "Irene Novak", "Seattle", "churned", "2026-03-04"),  # churned
    (4, "Carol Davis", "Denver", "active", "2026-03-04"),    # unchanged
    (6, "Henry Park", "Phoenix", "active", "2026-03-04"),    # new
    (7, "Maya Chen", "Boston", "active", "2026-03-04"),      # new
]

SRC_PAYMENTS = [
    # (payment_id, payment_date, amount, arrived_at)
    (1, "2026-03-01", 10000, "2026-03-01"),
    (2, "2026-03-01", 20000, "2026-03-01"),
    (3, "2026-03-02", 15000, "2026-03-02"),
    (4, "2026-03-03", 8000, "2026-03-03"),
    (5, "2026-03-03", 12000, "2026-03-03"),
    (6, "2026-03-02", 3000, "2026-03-05"),   # late: dated Mar 2, arrived Mar 5
]

# Day 57: partition pruning. fact_events is 12 months x 1,000 rows.
# Same shape every month: regions cycle East/West/North/South (250
# each), customer_id cycles 1..100 (10 rows each), amount is
# 100 + (i*37 mod 900), so every month sums to $548,300 and the
# year to $6,579,600. event_month is the partition key.
EVENT_REGIONS = ["East", "West", "North", "South"]


def fact_event_rows() -> list[tuple]:
    """The 12,000 fact_events rows: event_id, event_date,
    event_month, region, customer_id, amount."""
    rows = []
    for month in range(1, 13):
        for i in range(1, 1001):
            rows.append((
                (month - 1) * 1000 + i,
                f"2025-{month:02d}-{(i % 28) + 1:02d}",
                f"2025-{month:02d}",
                EVENT_REGIONS[(i - 1) % 4],
                ((i - 1) % 100) + 1,
                100 + ((i * 37) % 900),
            ))
    return rows


FACT_EVENTS = fact_event_rows()

# Day 58: point-in-time-correct joins. 8 training events, 8 feature
# versions of lifetime_spend for 3 customers. Two clocks per version:
# feature_ts (when true) and ingested_ts (when known). Deliberate
# traps: customer 1 has a late correction (450 effective Feb 1,
# ingested Feb 3, replacing the 500 ingested Feb 1); customer 2 has
# two versions at the identical feature_ts and ingested_ts (260 vs
# 275 on Feb 15 - version_id is the deterministic tie-break);
# customer 3's first feature (Feb 10) postdates event 7 (Jan 5) and
# is 111 days stale by event 8 (Jun 1).
TRAINING_EVENTS = [
    # event_id, customer_id, event_ts, label
    (1, 1, "2026-01-10", 0),
    (2, 1, "2026-02-02", 0),
    (3, 1, "2026-02-10", 1),
    (4, 1, "2026-03-10", 1),
    (5, 2, "2026-01-20", 0),
    (6, 2, "2026-02-20", 1),
    (7, 3, "2026-01-05", 0),
    (8, 3, "2026-06-01", 0),
]

CUSTOMER_FEATURES = [
    # version_id, customer_id, feature_ts, ingested_ts, lifetime_spend
    (1, 1, "2026-01-01", "2026-01-01", 100),
    (2, 1, "2026-02-01", "2026-02-01", 500),
    (3, 1, "2026-02-01", "2026-02-03", 450),  # late correction
    (4, 1, "2026-03-01", "2026-03-01", 900),
    (5, 2, "2026-01-15", "2026-01-15", 200),
    (6, 2, "2026-02-15", "2026-02-15", 260),
    (7, 2, "2026-02-15", "2026-02-15", 275),  # same-ts tie, wins on version_id
    (8, 3, "2026-02-10", "2026-02-10", 50),
]


# Day 59: 8 short docs. Doc 1 mentions postgres 4 times in total
# (title + body) so BM25 ranks it above doc 2; doc 5 carries the
# diacritic trap (Café); docs 3 and 4 both contain "lag" once in
# title and once in body, an exact BM25 tie.
DOCS = [
    # id, title, body
    (1, "Postgres connection pooling",
     "postgres pooling pgbouncer postgres connections postgres tuning"),
    (2, "Postgres backups and restore",
     "postgres backup restore point in time recovery wal archiving"),
    (3, "MySQL replication lag",
     "mysql replica lag seconds behind source binlog"),
    (4, "Kafka consumer lag",
     "kafka consumer group lag offsets partitions streaming"),
    (5, "Café menu data import",
     "café menu import csv prices dishes"),
    (6, "Database indexing basics",
     "btree index database queries selectivity composite index"),
    (7, "Vector search with embeddings",
     "embeddings vector cosine similarity nearest neighbors ann index"),
    (8, "Full text search ranking",
     "full text search bm25 ranking tokens inverted index"),
]

# Day 59 embeddings: 4 illustrative axes (1=database, 2=streaming,
# 3=search, 4=food), hand-set values, one component per row because
# SQLite has no native vector type. NOT a real embedding model.
_DOC_VECTORS_RAW = {
    1: (0.95, 0.05, 0.10, 0.00),
    2: (0.90, 0.00, 0.05, 0.00),
    3: (0.85, 0.20, 0.00, 0.00),
    4: (0.10, 0.95, 0.05, 0.00),
    5: (0.05, 0.00, 0.10, 0.95),
    6: (0.80, 0.00, 0.35, 0.00),
    7: (0.20, 0.00, 0.95, 0.00),
    8: (0.15, 0.00, 0.90, 0.00),
}
DOC_VECTORS = [
    (doc_id, dim, value)
    for doc_id, vec in _DOC_VECTORS_RAW.items()
    for dim, value in enumerate(vec, start=1)
]

# The query "database tuning" as a vector on the same axes.
QUERY_VECTOR = [(1, 0.90), (2, 0.10), (3, 0.30), (4, 0.00)]

# Labeled expected set: a search for postgres (even misspelled
# "postgress") should return docs 1 and 2. Recall is measured
# against this, never eyeballed.
EXPECTED_RESULTS = [("postgres", 1), ("postgres", 2)]


# --- Day 60 capstone: one trustworthy daily revenue mart -----------
# Raw grain: one row per (order_id, version). Order 1 was corrected
# 90 -> 100; order 3 completed at 200, then refunded; order 7 was
# cancelled; order 5 arrived 3 days late (inside the 7-day window);
# order 8 arrived 19 days late (outside it - quarantine).
ORDER_VERSIONS = [
    # order_id, version, business_date, amount, status, updated_at, ingested_at
    (1, 1, "2026-03-01", 90, "completed", "2026-03-01 09:00", "2026-03-01 09:05"),
    (1, 2, "2026-03-01", 100, "completed", "2026-03-01 11:00", "2026-03-01 11:05"),
    (2, 1, "2026-03-01", 50, "completed", "2026-03-01 10:00", "2026-03-01 10:05"),
    (3, 1, "2026-03-01", 200, "completed", "2026-03-01 12:00", "2026-03-01 12:05"),
    (3, 2, "2026-03-01", 200, "refunded", "2026-03-02 08:00", "2026-03-02 08:05"),
    (4, 1, "2026-03-02", 80, "completed", "2026-03-02 09:00", "2026-03-02 09:05"),
    (5, 1, "2026-03-02", 120, "completed", "2026-03-02 15:00", "2026-03-05 09:00"),
    (6, 1, "2026-03-03", 60, "completed", "2026-03-03 09:00", "2026-03-03 09:05"),
    (7, 1, "2026-03-03", 40, "cancelled", "2026-03-03 10:00", "2026-03-03 10:05"),
    (8, 1, "2026-03-01", 30, "completed", "2026-03-01 13:00", "2026-03-20 09:00"),
]

# Orders 1 and 5 paid in split tender (two rows each) - the fan-out
# trap. Every deduped completed order's payments sum to its amount,
# including quarantined order 8 (440 total vs 410 in the mart).
PAYMENTS = [
    # payment_id, order_id, amount
    (1, 1, 60),
    (2, 1, 40),
    (3, 2, 50),
    (4, 4, 80),
    (5, 5, 70),
    (6, 5, 50),
    (7, 6, 60),
    (8, 8, 30),
]

# Finance's independent daily totals - the reconciliation target.
FINANCE_TOTALS = [
    ("2026-03-01", 150),
    ("2026-03-02", 200),
    ("2026-03-03", 60),
]

def create_company_db(path: str = ":memory:") -> sqlite3.Connection:
    """Build the seeded company database.

    Autocommit mode (isolation_level=None): every statement commits
    immediately unless the caller wraps it in an explicit BEGIN ...
    COMMIT. Pass a file path for the on-disk database the
    two-connection problems need, or a shared-cache URI
    (file:...?mode=memory&cache=shared) for the dirty-read problem -
    two connections cannot share an in-memory database any other way.
    """
    conn = sqlite3.connect(path, isolation_level=None, uri=True)
    conn.execute(
        """CREATE TABLE departments (
            dept_name TEXT PRIMARY KEY, location TEXT NOT NULL, budget INTEGER NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE employees (
            id INTEGER PRIMARY KEY, name TEXT NOT NULL, department TEXT NOT NULL,
            title TEXT NOT NULL, salary INTEGER NOT NULL, manager_id INTEGER)"""
    )
    conn.execute(
        """CREATE TABLE projects (
            project_id INTEGER PRIMARY KEY, project_name TEXT NOT NULL,
            status TEXT NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE assignments (
            employee_id INTEGER NOT NULL, project_id INTEGER NOT NULL,
            hours INTEGER NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE project_tags (
            project_id INTEGER NOT NULL, tag TEXT NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE orders (
            order_id INTEGER PRIMARY KEY, employee_id INTEGER NOT NULL,
            region TEXT NOT NULL, amount INTEGER, order_date TEXT NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE scores (
            name TEXT NOT NULL, score_text TEXT NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE staged_orders (
            order_id INTEGER PRIMARY KEY, amount_text TEXT)"""
    )
    conn.execute(
        """CREATE TABLE employee_refs (
            id_text TEXT NOT NULL, code TEXT NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE raw_amounts (
            raw_text TEXT NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE staged_raw (
            order_id INTEGER PRIMARY KEY, customer_raw TEXT NOT NULL,
            amount_text TEXT NOT NULL, date_text TEXT NOT NULL,
            region_raw TEXT NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE newsletter (
            email TEXT PRIMARY KEY)"""
    )
    conn.execute(
        """CREATE TABLE webinar (
            email TEXT PRIMARY KEY)"""
    )
    conn.execute(
        """CREATE TABLE unsubscribed (
            email TEXT PRIMARY KEY)"""
    )
    conn.execute(
        """CREATE TABLE online_orders (
            customer TEXT NOT NULL, amount INTEGER NOT NULL,
            order_date TEXT NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE store_orders (
            customer TEXT NOT NULL, amount INTEGER NOT NULL,
            order_date TEXT NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE components (
            parent TEXT NOT NULL, child TEXT NOT NULL,
            qty INTEGER NOT NULL, unit_cost REAL)"""
    )
    conn.execute(
        """CREATE TABLE monthly_sales_wide (
            name TEXT PRIMARY KEY, jan INTEGER, feb INTEGER, mar INTEGER)"""
    )
    conn.execute(
        """CREATE TABLE dim_employee_scd (
            employee_id INTEGER NOT NULL, name TEXT NOT NULL,
            department TEXT NOT NULL, region TEXT NOT NULL,
            salary INTEGER NOT NULL, previous_region TEXT,
            valid_from TEXT NOT NULL, valid_to TEXT NOT NULL,
            is_current INTEGER NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE stg_employee_changes (
            employee_id INTEGER NOT NULL, name TEXT NOT NULL,
            department TEXT NOT NULL, region TEXT NOT NULL,
            salary INTEGER NOT NULL, change_type TEXT NOT NULL,
            effective_date TEXT NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE crm_contacts (
            id INTEGER PRIMARY KEY, name TEXT NOT NULL,
            email TEXT NOT NULL, source TEXT NOT NULL,
            created TEXT NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE order_events (
            event_id INTEGER PRIMARY KEY, seller TEXT NOT NULL,
            region TEXT NOT NULL, amount INTEGER NOT NULL,
            event_ts TEXT NOT NULL, arrived_at TEXT NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE load_state (
            model TEXT PRIMARY KEY, watermark TEXT NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE mart_daily_sales (
            sale_date TEXT NOT NULL, seller TEXT NOT NULL,
            total INTEGER NOT NULL,
            PRIMARY KEY (sale_date, seller))"""
    )
    conn.execute(
        """CREATE TABLE page_views (
            id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL,
            page TEXT NOT NULL, country TEXT NOT NULL,
            event_type TEXT NOT NULL, viewed_at TEXT NOT NULL,
            duration_ms INTEGER NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE accounts (
            account_id INTEGER PRIMARY KEY, holder TEXT NOT NULL,
            balance INTEGER NOT NULL,
            CHECK (balance >= 0 AND balance <= 10000))"""
    )
    conn.execute(
        """CREATE TABLE app_users (
            user_id INTEGER PRIMARY KEY, signup_date TEXT NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE user_activity (
            user_id INTEGER NOT NULL, activity_date TEXT NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE src_sales (
            order_id INTEGER PRIMARY KEY, sale_date TEXT NOT NULL,
            seller TEXT NOT NULL, amount INTEGER NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE stg_sales_mar02_corrected (
            order_id INTEGER PRIMARY KEY, sale_date TEXT NOT NULL,
            seller TEXT NOT NULL, amount INTEGER NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE dim_customer (
            customer_id INTEGER PRIMARY KEY, name TEXT NOT NULL,
            city TEXT NOT NULL, status TEXT NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE stg_customer_updates (
            customer_id INTEGER NOT NULL, name TEXT NOT NULL,
            city TEXT NOT NULL, status TEXT NOT NULL,
            updated_at TEXT NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE src_payments (
            payment_id INTEGER PRIMARY KEY, payment_date TEXT NOT NULL,
            amount INTEGER NOT NULL, arrived_at TEXT NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE mart_payment_daily (
            payment_date TEXT PRIMARY KEY, total INTEGER NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE etl_state (
            pipeline TEXT PRIMARY KEY, watermark TEXT)"""
    )
    conn.execute(
        """CREATE TABLE fact_events (
            event_id INTEGER PRIMARY KEY, event_date TEXT NOT NULL,
            event_month TEXT NOT NULL, region TEXT NOT NULL,
            customer_id INTEGER NOT NULL, amount INTEGER NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE transfer_log (
            transfer_id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_account INTEGER, to_account INTEGER,
            amount INTEGER NOT NULL, status TEXT NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE training_events (
            event_id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL,
            event_ts TEXT NOT NULL, label INTEGER NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE customer_features (
            version_id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL,
            feature_ts TEXT NOT NULL, ingested_ts TEXT NOT NULL,
            lifetime_spend INTEGER NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE docs (
            id INTEGER PRIMARY KEY, title TEXT NOT NULL,
            body TEXT NOT NULL)"""
    )
    conn.execute(
        """CREATE VIRTUAL TABLE docs_fts USING fts5(
            title, body, content='docs', content_rowid='id')"""
    )
    conn.execute(
        """CREATE TABLE doc_vectors (
            doc_id INTEGER NOT NULL, dim INTEGER NOT NULL,
            value REAL NOT NULL, PRIMARY KEY (doc_id, dim))"""
    )
    conn.execute(
        """CREATE TABLE query_vector (
            dim INTEGER PRIMARY KEY, value REAL NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE expected_results (
            query_name TEXT NOT NULL, doc_id INTEGER NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE order_versions (
            order_id INTEGER NOT NULL, version INTEGER NOT NULL,
            business_date TEXT NOT NULL, amount INTEGER NOT NULL,
            status TEXT NOT NULL, updated_at TEXT NOT NULL,
            ingested_at TEXT NOT NULL,
            PRIMARY KEY (order_id, version))"""
    )
    conn.execute(
        """CREATE TABLE payments (
            payment_id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL,
            amount INTEGER NOT NULL)"""
    )
    conn.execute(
        """CREATE TABLE finance_totals (
            business_date TEXT PRIMARY KEY, revenue INTEGER NOT NULL)"""
    )
    # daily_revenue_mart starts EMPTY: the capstone build fills it.
    # Grain: one row per business_date, enforced by the primary key.
    conn.execute(
        """CREATE TABLE daily_revenue_mart (
            business_date TEXT PRIMARY KEY,
            order_count INTEGER NOT NULL, revenue INTEGER NOT NULL)"""
    )
    conn.executemany("INSERT INTO departments VALUES (?, ?, ?)", DEPARTMENTS)
    conn.executemany("INSERT INTO employees VALUES (?, ?, ?, ?, ?, ?)", EMPLOYEES)
    conn.executemany("INSERT INTO projects VALUES (?, ?, ?)", PROJECTS)
    conn.executemany("INSERT INTO assignments VALUES (?, ?, ?)", ASSIGNMENTS)
    conn.executemany("INSERT INTO project_tags VALUES (?, ?)", PROJECT_TAGS)
    conn.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?)", ORDERS)
    conn.executemany("INSERT INTO scores VALUES (?, ?)", SCORES)
    conn.executemany("INSERT INTO staged_orders VALUES (?, ?)", STAGED_ORDERS)
    conn.executemany("INSERT INTO employee_refs VALUES (?, ?)", EMPLOYEE_REFS)
    conn.executemany("INSERT INTO raw_amounts VALUES (?)", RAW_AMOUNTS)
    conn.executemany("INSERT INTO staged_raw VALUES (?, ?, ?, ?, ?)", STAGED_RAW)
    conn.executemany("INSERT INTO newsletter VALUES (?)", NEWSLETTER)
    conn.executemany("INSERT INTO webinar VALUES (?)", WEBINAR)
    conn.executemany("INSERT INTO unsubscribed VALUES (?)", UNSUBSCRIBED)
    conn.executemany("INSERT INTO online_orders VALUES (?, ?, ?)", ONLINE_ORDERS)
    conn.executemany("INSERT INTO store_orders VALUES (?, ?, ?)", STORE_ORDERS)
    conn.executemany("INSERT INTO components VALUES (?, ?, ?, ?)", COMPONENTS)
    conn.executemany("INSERT INTO monthly_sales_wide VALUES (?, ?, ?, ?)", MONTHLY_WIDE)
    conn.executemany("INSERT INTO crm_contacts VALUES (?, ?, ?, ?, ?)", CRM_CONTACTS)
    conn.executemany("INSERT INTO dim_employee_scd VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", DIM_EMPLOYEE_SCD)
    conn.executemany("INSERT INTO stg_employee_changes VALUES (?, ?, ?, ?, ?, ?, ?)", STG_EMPLOYEE_CHANGES)
    conn.executemany("INSERT INTO order_events VALUES (?, ?, ?, ?, ?, ?)", ORDER_EVENTS)
    conn.executemany("INSERT INTO page_views VALUES (?, ?, ?, ?, ?, ?, ?)", page_view_rows())
    conn.executemany("INSERT INTO accounts VALUES (?, ?, ?)", ACCOUNTS)
    conn.executemany("INSERT INTO app_users VALUES (?, ?)", APP_USERS)
    conn.executemany("INSERT INTO user_activity VALUES (?, ?)", USER_ACTIVITY)
    conn.executemany("INSERT INTO src_sales VALUES (?, ?, ?, ?)", SRC_SALES)
    conn.executemany(
        "INSERT INTO stg_sales_mar02_corrected VALUES (?, ?, ?, ?)",
        STG_SALES_MAR02_CORRECTED,
    )
    conn.executemany("INSERT INTO dim_customer VALUES (?, ?, ?, ?)", DIM_CUSTOMER)
    conn.executemany(
        "INSERT INTO stg_customer_updates VALUES (?, ?, ?, ?, ?)",
        STG_CUSTOMER_UPDATES,
    )
    conn.executemany("INSERT INTO src_payments VALUES (?, ?, ?, ?)", SRC_PAYMENTS)
    conn.executemany("INSERT INTO fact_events VALUES (?, ?, ?, ?, ?, ?)", FACT_EVENTS)
    conn.executemany("INSERT INTO training_events VALUES (?, ?, ?, ?)", TRAINING_EVENTS)
    conn.executemany(
        "INSERT INTO customer_features VALUES (?, ?, ?, ?, ?)", CUSTOMER_FEATURES
    )
    conn.executemany("INSERT INTO docs VALUES (?, ?, ?)", DOCS)
    conn.executemany("INSERT INTO doc_vectors VALUES (?, ?, ?)", DOC_VECTORS)
    conn.executemany("INSERT INTO query_vector VALUES (?, ?)", QUERY_VECTOR)
    conn.executemany(
        "INSERT INTO expected_results VALUES (?, ?)", EXPECTED_RESULTS
    )
    conn.executemany(
        "INSERT INTO order_versions VALUES (?, ?, ?, ?, ?, ?, ?)",
        ORDER_VERSIONS,
    )
    conn.executemany("INSERT INTO payments VALUES (?, ?, ?)", PAYMENTS)
    conn.executemany(
        "INSERT INTO finance_totals VALUES (?, ?)", FINANCE_TOTALS
    )
    conn.execute("INSERT INTO docs_fts(docs_fts) VALUES ('rebuild')")
    # mart_payment_daily and etl_state start EMPTY: loads fill them.
    # transfer_log starts EMPTY: transfers write it.
    # load_state and mart_daily_sales start EMPTY: loads fill them.
    conn.execute("CREATE INDEX idx_employees_salary ON employees(salary)")
    conn.commit()
    return conn


def create_company_db_file(path: str) -> sqlite3.Connection:
    """Build the seeded company database on disk at `path`.

    Same content as create_company_db, but a real file, so two
    connections can open it at once - the dirty-read and locking
    problems need that. The caller owns closing it.
    """
    return create_company_db(path)


if __name__ == "__main__":
    conn = create_company_db()
    for table in ("departments", "employees", "projects", "assignments", "project_tags", "orders",
                  "scores", "staged_orders", "employee_refs", "raw_amounts", "staged_raw",
                  "newsletter", "webinar", "unsubscribed", "online_orders", "store_orders",
                  "components", "monthly_sales_wide", "crm_contacts",
                  "dim_employee_scd", "stg_employee_changes",
                  "order_events", "load_state", "mart_daily_sales",
                  "page_views", "accounts", "transfer_log",
                  "app_users", "user_activity",
                  "src_sales", "stg_sales_mar02_corrected",
                  "dim_customer", "stg_customer_updates",
                  "src_payments", "mart_payment_daily", "etl_state", "fact_events",
                  "training_events", "customer_features", "docs",
                  "doc_vectors", "query_vector", "expected_results",
                  "order_versions", "payments", "finance_totals",
                  "daily_revenue_mart"):
        count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"{table}: {count} rows")
