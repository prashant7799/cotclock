**38 of 257 weekly reports:** a backtest that treats each CFTC Commitments of Traders report as public at "report date + 3 days at 15:30 New York time" uses the report before it was public.

The Commitments of Traders (COT) report shows how many futures contracts each group of traders holds in a market on one day, the report date. Until December 2026 that day was normally a Tuesday, and the report came out on Friday at 15:30 New York time, or later after a holiday, a shutdown or an incident. Now it comes out twice a week (see the last section).

cotclock is a point-in-time store for this report. It takes the release time of each report from the CFTC schedule and notices, so a backtest can ask "what was known at this moment?" and get only reports that were already public.

## What it does

- `cotclock fetch` downloads one version of the COT report, called Legacy Futures-Only, for 30 markets (`config/markets.csv`) from the CFTC API. It saves the rows as they came, in a Parquet file with the fetch time.
- `seeds/release_calendar.csv` is the release calendar: the release time of each report since January 2022, and 98 of the 104 releases that the CFTC plans for 2027. Normal weeks follow the CFTC rule (Friday at 15:30 New York time, and since 16 Dec 2026 Wednesday too). Every changed date (holidays, a 2023 cyber incident, the 2025 shutdown, the twice-weekly switch) and every 2027 date cites its source. 13 planned dates that the CFTC later replaced stay in the file, marked in the column `superseded_by`.
- `sql/01_positions_known.sql` joins the rows to the calendar, so each row gets `known_at`, the release time of its report. `sql/02_as_of.sql` returns the newest row per market that was public at a given moment. `docs/explain_as_of.md` explains its query plan.
- `make measure` compares the naive rule (report date + 3 days at 15:30 New York time) with the calendar and writes `results/naive_lag.md`.
- `make mart` builds two tables in a DuckDB file, with dbt. `fct_positions_known` is the same join, but a changed number becomes a new version. `fct_net_position_zscore` compares the net position with the last 52 weeks (see "The mart").


## How to run it

You need make and uv, the Python package manager. uv installs Python 3.12 and the packages. Run the commands in the root folder of this repository.

```bash
uv sync
uv run cotclock fetch --since 2022-01-01
make measure
make mart
make check
```

With a download from 12 Dec 2026 or later, `make measure` prints `38 of 258 weekly reports early`: one report more than at the top of this page (2026-12-08, the last weekly report, which came out on time). If a downloaded report has no calendar row, `make measure` stops with an error. Expect this with a download made after the release of 20 Jan 2027 (see "What is not done").

`make check` runs ruff, mypy and pytest. The tests need no download: they use a small CFTC sample in `tests/fixtures/` and the calendar.

To ask what was known at one moment, save this as `ask.py` and run `uv run python ask.py`:

```python
from datetime import datetime
from pathlib import Path

from cotclock.asof import as_of, connect
from cotclock.calendar import NEW_YORK

con = connect("data/raw/legacy_fo/*.parquet", Path("seeds/release_calendar.csv"))
rows = as_of(con, datetime(2023, 2, 20, 12, 0, tzinfo=NEW_YORK))
print(len(rows), rows[0]["report_date"])  # 30 2023-01-24
```

At noon on 20 Feb 2023 the newest public report was the one of 2023-01-24. The naive rule would already use the report of 2023-02-14, which came out on 8 Mar 2023.

## The number

- Data: one fetch on 10 Dec 2026, report dates 2022-01-04 to 2026-12-01: 257 weekly reports, 30 markets, 7,710 rows.
- The 38 weeks: 17 holiday shifts (72 hours each), 13 reports in the CFTC catch-up plan after the 2025 shutdown, 7 reports delayed by the 2023 cyber incident, and one report with Monday data, 2023-07-03 (Monday + 3 days is Thursday, but it came out on Friday: 24 hours).
- The worst case is the report of 2025-09-30: the naive rule uses it 1129 hours (47 days) before it was public. All 38 weeks are listed in `results/naive_lag.md`, and `BUGS.md` explains the two long delays (entries 6 and 7).
- Check against the API, which stores the time when each row was added (`:created_at`): the rows of all 38 reports arrived within one minute after the calendar time. For 19 of them the CFTC notice gives only the day. I assumed 15:30, and the API confirms it. Of the other 219 reports, 180 arrived within 90 seconds, 3 came 42 minutes to 2 hours 9 minutes late (`BUGS.md`, entry 8), and 36 (up to report 2022-09-06) cannot be checked, because the API got them all at once on 13 Sep 2022.
- The same data gives the same `results/naive_lag.md`, byte for byte.
- The number covers weekly reports only. From report date 2026-12-14 the COT report comes out twice a week. For the three twice-weekly reports up to 2026-12-21, the naive rule is 24 hours late, not early.

## The mart

`make mart` builds a small dbt project (the folder `dbt/`) on DuckDB. It reads the downloaded files and the release calendar, runs the unit tests and writes the database file `data/cotclock.duckdb`.

`fct_positions_known` has one row per market, report date and version. `known_at` is the moment from which a backtest may use the row:

- Version 1 is the first copy that was downloaded. It counts from the release time in the calendar.
- If a later download has other numbers for the same report, that copy is a new version. It counts from the time of that download. The simpler rule "the newest copy wins" would put a later correction into the past.
- A report without a calendar row is not dropped. Its version 1 stays in the table with an empty `known_at`. A later version of it counts from its download, like any other.

The question from above, asked in the mart:

```python
import duckdb

con = duckdb.connect("data/cotclock.duckdb", read_only=True)
rows = con.execute("""
    SELECT code, report_date, noncomm_long - noncomm_short AS net_position
    FROM fct_positions_known
    WHERE known_at <= TIMESTAMPTZ '2023-02-20 12:00:00 America/New_York'
    QUALIFY ROW_NUMBER() OVER (PARTITION BY code ORDER BY report_date DESC, version DESC) = 1
    ORDER BY code
""").fetchall()
print(len(rows), rows[0][1])  # 30 2023-01-24
```

With the download of 10 Dec 2026 the table has 7,710 rows, all version 1. A second download on 26 Dec 2026 brought four new reports (120 rows) and no changed number. So the version rule is tested with a made-up market (`dbt/models/marts/_unit_tests.yml`).
`fct_net_position_zscore` compares the net position of the non-commercial traders (long minus short) with the last 52 weeks: z-score = (net position - mean) / standard deviation.

- The window is the report itself and the 360 days before it. That is exactly 52 weekly reports. It counts days, not rows: since December 2026 the report comes twice a week, and 52 rows would soon cover only about half a year.
- The z-score is empty when the window has fewer than 52 reports, so for the 51 oldest reports of each market. With the download of 10 Dec 2026 the table has 7,710 rows and 6,180 z-scores.
- No z-score uses a later report: in all 7,710 rows, every report in the window was already public when the report itself came out.
- A mean over the whole history would use later reports. Example: the 10-year Treasury note, report 2023-01-17. Compared with the last 52 weeks, its net short position was unusually large (z-score -2.62). Compared with the whole history it looks normal (0.45), because the short positions of the next years were much larger. In January 2023 nobody could know that.
- How often this matters: take the mean and the standard deviation over all reports from January 2022 up to each report. Add the later reports too, and 525 of the 6,180 rows change their answer to "is the net position 2 or more standard deviations away from the mean?" (`dbt/analyses/look_ahead_in_the_mean.sql`).



## What is not done
- Planned for v0.1: tests on the finished tables of the mart.

- Planned for v0.1: a 52-week z-score in the mart, and tests on the finished tables.

- Planned for v0.2: scheduled runs in the cloud, a diff between two fetches, and an alert when a report is late.
- The 2027 rows are planned dates, up to the release of 29 Dec 2027. They come from the CFTC schedule of 14 Dec 2026, which the CFTC calls tentative. It prints only release days, so the report dates follow its rule: Monday data on Wednesday, Wednesday data on Friday. For the five Friday releases that a holiday moves to a Monday, I assume that the data day stays Wednesday. If the CFTC moves a release, its row must be replaced.
- Six releases on that schedule have no row: 20 Jan, 17 Feb, 2 Jun, 7 Jul, 8 Sep and 13 Oct 2027. Each one is a Wednesday after a Monday holiday, and I found no CFTC page that says which day's data it will carry. After each of these releases a new download has a report date without a calendar row, and `make measure` stops with an error until the row is added.
- For the first copy of a report, `known_at` is the scheduled release time, not the arrival in the API (see "The number").
- The z-score uses the first copy of each report (version 1), so a later correction does not change it. Each report counts once: in 2027 the newer weeks have two reports, so they count twice as much as the older ones.

- The values are the ones in the API on the day of the download. The CFTC updated the rows of one report after its release (2022-10-04, on 14 Oct 2022), and an as-of query for that week returns the updated rows. For my 30 markets the numbers are the same as on the original report pages (`BUGS.md`, entry 9).
- Each `cotclock fetch` adds a new Parquet file. The mart keeps a changed number as a new version (see "The mart"). `as_of()` and `sql/02_as_of.sql` read the raw files and do not have this rule: with two fetches of the same report they may return either copy. With more than one fetch, ask the mart.
- The mart is not built in CI, because there is no download there. Its unit tests run only with `make mart`.

- Only the Legacy Futures-Only report. The other COT reports are not covered.
- The tests never read `data/`. They use 50 rows from June to November 2026, without the long delays of 2023 and 2025, and one made-up row for a report that had two release plans. A change in the live data, like the twice-weekly switch, does not make CI fail.

## Similar projects

To my knowledge, related tools are of two kinds: scripts and libraries that download COT data, and point-in-time databases for other data, such as company fundamentals or economic releases. cotclock is small and narrow: the release calendar of one CFTC report, a source for every date that moved, and a test that asks 500 times "what was known at this moment?" on the 50-row sample and never gets a row from the future.

## Data source and terms

The data comes from the U.S. Commodity Futures Trading Commission (CFTC): the Commitments of Traders, Legacy Futures-Only report, dataset 6dca-aqww on publicreporting.cftc.gov. No API key is needed. `cotclock fetch` downloads it into `data/`, which is not in this repository. The repository keeps two small pieces of CFTC information: `tests/fixtures/legacy_fo_sample.json`, a 50-row sample used by the tests, and the release dates in `seeds/release_calendar.csv`. The dates of normal weeks up to 2026 come from the CFTC rule, changed dates from CFTC pages (one from a third-party copy of a CFTC notice), and the 2027 dates from the CFTC schedule page.

The CFTC web policy (https://www.cftc.gov/WebPolicy/index.htm) says government information on its website is in the public domain, and asks for acknowledgement when it is reused. This section is that acknowledgement. The MIT license in `LICENSE` covers the code and the documents of this repository, not the CFTC data. cotclock is not affiliated with or endorsed by the CFTC. The CFTC makes no guarantee about the accuracy of its data, and neither does this project.

## The twice-weekly change

On 27 Oct 2026 the CFTC announced that the COT report would come out twice a week by the end of 2026 (press release 9316-26). On 14 Dec 2026 it set the start date: from 16 Dec 2026, Monday data comes out on Wednesday and Wednesday data on Friday, at 15:30 New York time (press release 9336-26, https://www.cftc.gov/PressRoom/PressReleases/9336-26). This happened while I was finishing v0.0.1.

- Before the fix, the calendar had no row for the new report dates. In that case `make measure` stops with an error, and `as_of()` keeps returning the last report it knows: old, but never from the future.
- The fix: calendar rows for the new reports, a `normal_release()` that switches to the new rule at report date 2026-12-14, a test for each rule, and the two weekly reports that the new schedule dropped (2026-12-15 and 2026-12-22) kept as old rows.
- The three new reports up to 2026-12-21 reached the API 7 to 11 seconds after 15:30 New York time on their release days.
