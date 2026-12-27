# EXPLAIN of sql/02_as_of.sql

DuckDB 2.0.1, EXPLAIN ANALYZE, as-of time 2023-02-20 12:00 New York, on data/ (7,710 rows).

The plan, shortened:

```text
Order By code                                               30 rows
  Hash Group By code, arg_max on report_date                30 rows
    Hash Join INNER on report_date                       1,680 rows
      Parquet scan, only the column "row"                7,710 rows
      Filter known_at <= as-of, superseded_by IS NULL       56 rows
        CSV scan, the release calendar                     373 rows
```

- Read the plan from the bottom up. It has two scans: the Parquet file (7,710 rows, only the `row` column is read) and the calendar CSV (373 rows).
- The `known_at <= $as_of` filter is not where I wrote it. DuckDB moved it down to the calendar scan, next to `superseded_by IS NULL`, so only 56 calendar rows reach the join.
- The parameter shows as `'2023-02-20 17:00:00+00'`: 12:00 in New York is 17:00 UTC. The plan compares moments, not clock times.
- The LEFT JOIN in the view `positions_known` (`sql/01_positions_known.sql`) became an INNER hash join. The filter drops rows with no `known_at` anyway, so a raw row without a calendar row could never stay. 1,680 rows come out (56 reports x 30 markets).
- There is no Window step. DuckDB turned `ROW_NUMBER() ... = 1` into a Hash Group By on `code` with `arg_max`, which keeps the row with the newest `report_date`: 30 rows.
- The last step is Order By `code`. The filter still runs before the ranking, so a future row can never be the newest one.
