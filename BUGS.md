# Data findings

Problems I found in the CFTC Commitments of Traders data and its release calendar while building cotclock.
Each entry says what happened, how I found it, the source, and what cotclock does about it.
Times are New York time unless they end in Z (UTC). "The naive rule" means: report date + 3 days at 15:30 New York time.

## 1. Some report dates are Mondays

- What cotclock does: each fetch is a new Parquet file with its own `fetched_at`, so a later change never overwrites an older copy. In the mart, a copy with other numbers is a new version, known from the fetch that brought it (`dbt/models/marts/fct_positions_known.sql`, unit test `a_correction_counts_from_its_fetch`). A changed name alone makes no new version. `as_of()` does not have this rule (README, "What is not done"). cotclock cannot see a change made before the first download.

- Found by: the DuckDB query `SELECT DISTINCT report_date ... WHERE dayname(report_date) <> 'Tuesday'` on data/ (2 rows). The new Monday and Wednesday dates came up in the API query of entry 10.
- Source: the 2023 schedule page, July row `07**` (`**` marks Monday data): https://web.archive.org/web/20230929025857/https://www.cftc.gov/MarketReports/CommitmentsofTraders/ReleaseSchedule/index.htm and the 2025 schedule page, November row `14**`: https://web.archive.org/web/20250830085239/https://www.cftc.gov/MarketReports/CommitmentsofTraders/ReleaseSchedule/index.htm
- What cotclock does: the calendar rows up to report 2026-12-01 start from the report dates in the data (`cotclock normal-rows`), not from a computed Tuesday. The rows after that come from the CFTC schedule and press release 9336-26. In the weekly era `normal_release()` uses the Friday of the report's own week, so a Monday report still gets that Friday. Test: `test_normal_release_weekly_is_friday_1530_new_york_time` (the 2025-11-10 case).

## 2. The API leaves out empty fields

- What happened: the rows of codes 13874A and 209742 have 130 fields, not 133. The fields `commodity`, `commodity_group_name` and `commodity_subgroup_name` are missing. In the fetch of 10 Dec 2026 that is 514 rows (2 codes x 257 report dates). The API does not send a field that has no value.
- Found by: `SELECT len(json_keys(row)) AS fields, count(*) FROM raw GROUP BY fields` on data/: 130 fields in 514 rows, 133 fields in 7,196 rows.
- Source: the API rows themselves, for example this row with 130 fields: <https://publicreporting.cftc.gov/resource/6dca-aqww.json?cftc_contract_market_code=13874A&%24limit=1>
- What cotclock does: `save_raw()` keeps each row as it came, as JSON. The SQL reads fields with `->>`, so a missing field becomes NULL instead of a crash.

## 3. Contract names change, codes do not

- What happened: on report 2022-02-08, 15 of my 30 markets got a new name. The 14 in the CFTC notice of 11 Feb 2022 got shorter names. Code 023651 changed in the same week, got a longer name, and is not on that list. Code 022651 was named "NY HARBOR USLD" on 2022-02-08 and "NY HARBOR ULSD" from 2022-02-15: a typo, fixed with no notice. The codes never changed.
- Found by: a rename query on data/: `lag(market) OVER (PARTITION BY code ORDER BY report_date)`, then count the rows where the name is different. Result: 15 codes on 2022-02-08 and 1 code on 2022-02-15. A second query on data/ shows the names of codes 022651 and 023651 on the reports of 2022-02-01 to 2022-02-15.
- Source: the special announcements page, 2022 entry "February 11, 2022": https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalSpecialAnnouncements/index.htm
- What cotclock does: `config/markets.csv` lists codes, the API filter asks for codes (`where_clause()`), and `sql/02_as_of.sql` ranks the rows per code (`PARTITION BY code`). The name is only a label.

## 4. The schedule page does not show every change

- What happened: (a) the report of 2025-01-07 came out on Monday 13 Jan 2025, not Friday 10 Jan (National Day of Mourning, 9 Jan 2025). The special announcements page says so; the schedule page still listed 10 January. (b) Since 14 Dec 2026 the live schedule page shows only December 2026 and 2027. The other 2026 dates are gone, so a link to the live page no longer proves them.
- Found by: comparing the special announcements page with web-archive copies of the schedule page, and a curl of the live page on 25 Dec 2026: its 2026 table has one row, December.
- Source: the special announcements entry "January 07, 2025" (link in entry 3), the 2025 schedule page (link in entry 1), the live page https://www.cftc.gov/MarketReports/CommitmentsofTraders/ReleaseSchedule/index.htm and the 2026 weekly table in the web-archive copy of 8 Jan 2026: https://web.archive.org/web/20260108202454/https://www.cftc.gov/zh-hans/node/132401 (the Chinese-language address of the same page; the text is English)
- What cotclock does: the 2025-01-07 row cites the announcement. The eight rows that cited the live page (the five active holiday shifts with a 2026 release date, the 2026-12-08 row, and the two old weekly plans for 2026-12-15 and 2026-12-22) now cite the 8 Jan 2026 copy, the earliest copy with the 2026 table.

## 5. A change that only a third-party copy and the API show

- What happened: the CFTC plan of 9 Dec 2025 put the report of 2025-12-23 out on 29 Dec 2025. A CFTC notice of 19 Dec 2025 moved it to Wednesday 31 Dec 2025 (federal offices closed on 24 and 26 Dec 2025). The notice is not on the special announcements page, which still shows 29 Dec. I found its text only in a third-party copy.
- Found by: the API arrival time. `min(:created_at)` for report 2025-12-23 is 2025-12-31T20:30:46Z, which is Wednesday 31 Dec 15:30, not 29 Dec.
- Source: press release 9147-25 (the plan of 9 Dec 2025): https://www.cftc.gov/PressRoom/PressReleases/9147-25 and the third-party copy, which is the source_url of the active 2025-12-23 row in `seeds/release_calendar.csv`.
- What cotclock does: the active 2025-12-23 row says 2025-12-31 15:30. The 29 Dec row stays in the seed as an old row (superseded_by 2025-12-19). Test: `test_every_old_row_was_replaced_by_a_later_notice`.

## 6. 2023: a third-party provider cyber incident delayed 7 reports

- What happened: in February 2023 a cyber incident at a third-party provider stopped some trade reporting. The CFTC delayed the COT report until all trades could be reported. The 7 reports from 2023-01-31 to 2023-03-14 came out late, between 24 Feb and 21 Mar 2023, and there was no report on Friday 17 Mar 2023. For four of these reports (2023-01-31 to 2023-02-21) the CFTC said that it modified the open interest of some markets to give its best estimate of positions. Of my 30 markets only contract code 134741 is affected, in report 2023-02-07.
- Found by: `sql/03_naive_vs_real.sql`: the naive rule is early for all 7 reports, by 96 to 504 hours (`results/naive_lag.md`). The API query of entry 9 shows that no row of report 2023-02-07 was changed after it arrived, so the estimate was never revised.
- Source: the CFTC staff statement of 2 Feb 2023, https://www.cftc.gov/PressRoom/SpeechesTestimony/cftcstatement020223, press releases https://www.cftc.gov/PressRoom/PressReleases/8655-23 and https://www.cftc.gov/PressRoom/PressReleases/8662-23, and the special announcements of 24 Feb to 21 Mar 2023 (link in entry 3).
- What cotclock does: 7 `incident` rows with the real release day of each report. An as-of query at 2023-02-20 12:00 gets the report of 2023-01-24, not a newer one.

## 7. 2025: a shutdown plan replaced by a second plan

- What happened: after the 2025 federal shutdown the CFTC published the delayed reports in order. Its plan of 18 Nov 2025 was replaced by a faster plan on 9 Dec 2025. The worst case: report 2025-09-30 came out on Wednesday 19 Nov 2025, 1129 hours (47 days 1 hour) after "report date + 3 days at 15:30 New York time".
- Found by: `sql/03_naive_vs_real.sql` and `make measure` (the worst case in `results/naive_lag.md`).
- Source: press releases https://www.cftc.gov/PressRoom/PressReleases/9138-25 (18 Nov 2025) and https://www.cftc.gov/PressRoom/PressReleases/9147-25 (9 Dec 2025)
- What cotclock does: both plans are in the seed. The 10 rows of the 18 Nov plan that the 9 Dec plan changed are old rows (superseded_by 2025-12-09). Only one row per report date is active. Tests: `test_every_old_row_was_replaced_by_a_later_notice` and `test_every_report_date_has_exactly_one_active_row`.

## 8. Rows that reached the API late, with no notice

- What happened: three reports reached the API much later than 15:30 on their release day: 2024-03-26 (42 minutes late), 2025-07-15 (2 hours 9 minutes late) and 2026-07-14 (1 hour 27 minutes late). The special announcements page has no notice for any of them. The 36 reports from 2022-01-04 to 2022-09-06 cannot be checked: the CFTC loaded them into the API together on 13 Sep 2022. All the others arrived within 90 seconds.
- Found by: the API query `$select=report_date_as_yyyy_mm_dd,min(:created_at)` for every report date since 2022, compared with the release times in the calendar. The three late ones: 2024-03-29T20:12:13Z, 2025-07-18T21:39:21Z and 2026-07-17T20:57:36Z (New York was UTC-4 on all three days).
- Source: the API with its `:created_at` field: <https://publicreporting.cftc.gov/resource/6dca-aqww.json?%24select=report_date_as_yyyy_mm_dd,min(:created_at)&%24where=report_date_as_yyyy_mm_dd%20in(%272024-03-26%27,%272025-07-15%27,%272026-07-14%27)&%24group=report_date_as_yyyy_mm_dd>
- What cotclock does: nothing yet. `known_at` is the release time in the calendar, not the arrival time. A backtest at 15:45 on 29 Mar 2024 sees a report that was not in the API yet. This is a known limit (README, "What is not done").

## 9. One silent update, although the FAQ says there are none

- What happened: the CFTC FAQ says historical data is not updated once published. But the 279 rows of report 2022-10-04 were updated on 14 Oct 2022, ten days after the report date. They are the only updated rows in the whole dataset. The API keeps no old copy, but the CFTC's original pages of this report are still online, last changed on 7 Oct 2022. For my 30 markets the open interest and the positions are the same there as in the API today. One thing is different: the original page has no name for code 020601. So the update looks like a name fix, not a change of numbers.
- Found by: the API query `$where=:updated_at>:created_at`, grouped by report date: one report date, 2022-10-04, 279 rows, `:updated_at` 2022-10-14T20:55:58Z. Then a comparison of the original pages of that report with data/: 30 markets, the same numbers, one missing name.
- Source: the COT page, FAQ 6: https://www.cftc.gov/MarketReports/CommitmentsofTraders/index.htm, the API query: <https://publicreporting.cftc.gov/resource/6dca-aqww.json?%24select=report_date_as_yyyy_mm_dd,max(:updated_at),count(*)&%24where=:updated_at%3E:created_at&%24group=report_date_as_yyyy_mm_dd> and the original report pages: https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalViewable/cot100422
- What cotclock does: each fetch is a new Parquet file with its own `fetched_at`, so a later change never overwrites an older copy. In the mart, a copy with other numbers is a new version, known from the fetch that brought it (`dbt/models/marts/fct_positions_known.sql`, unit test `a_correction_counts_from_its_fetch`). A changed name alone makes no new version. `as_of()` does not have this rule (README, "What is not done"). cotclock cannot see a change made before the first download.


## 10. Twice a week from 16 Dec 2026

- What happened: on 27 Oct 2026 the CFTC announced a twice-weekly COT report by the end of 2026, with no start date. On 14 Dec 2026 it set the start date. Since Wednesday 16 Dec 2026 the COT report comes out twice a week: Monday data on Wednesday and Wednesday data on Friday, both at 15:30. The last weekly report is 2026-12-08. The old 2026 schedule also had weekly reports for 2026-12-15 and 2026-12-22. The new schedule dropped them. The API field `yyyy_report_week_ww` changed its meaning: it now counts reports, not weeks (2026-12-14 is "2026 Report Week 50", 2026-12-16 is "2026 Report Week 51" and 2026-12-21 is "2026 Report Week 52"). On 26 Dec 2026, FAQ 5 on the COT page (link in entry 9) still described the weekly Friday release. Open on 26 Dec 2026: the schedule page lists no release for the data of Wednesday 2026-12-23 (Christmas week).
- Found by: the grouped curl of `min(:created_at)` per report date since 2026-12-01 (2026-12-16T20:30:11Z for report 2026-12-14, 2026-12-18T20:30:10Z for report 2026-12-16 and 2026-12-23T20:30:07Z for report 2026-12-21), and the same curl with `yyyy_report_week_ww`.
- Source: press release 9316-26 (27 Oct 2026, the plan): https://www.cftc.gov/PressRoom/PressReleases/9316-26, press release 9336-26 (14 Dec 2026, the start date): https://www.cftc.gov/PressRoom/PressReleases/9336-26 and the schedule page in the web-archive copy of 14 Dec 2026: https://web.archive.org/web/20261214174922/https://www.cftc.gov/MarketReports/CommitmentsofTraders/ReleaseSchedule/index.htm
- What cotclock does: `normal_release()` switches rule at report date 2026-12-14 (`TWICE_WEEKLY_FROM`). The seed has rows for 2026-12-14, 2026-12-16 and 2026-12-21, one for the scheduled 2026-12-28, and 98 rows for the 2027 schedule, which the CFTC calls tentative. The 2026-12-15 and 2026-12-22 rows are old rows (superseded_by 2026-12-14, not 2026-10-27: the October plan gave no date, and until 14 Dec the schedule page still listed weekly releases on 18 and 28 December). The measured number covers the weekly reports only (`sql/03_naive_vs_real.sql`), and a report date with no calendar row still stops `make measure`. Tests: `test_normal_release_twice_weekly_is_two_days_later` and `test_every_report_date_has_exactly_one_active_row`.

## 11. The 2027 schedule does not say which data six releases carry

- What happened: the CFTC schedule for 2027 prints 104 release days and no data days. The data day comes from its rule: Monday data on Wednesday, Wednesday data on Friday. Six of those Mondays are federal holidays (18 Jan, 15 Feb, 31 May, 5 Jul, 6 Sep and 11 Oct 2027). The Wednesday release after each of them is still on the list, with no word about its data. The schedule pages of 2023 and 2025 had a mark for a holiday on the data day (`**`, Monday data). The 2027 list has no such mark.
- Found by: comparing the list with `normal_release()`. 93 releases follow the rule, 5 are Mondays with a star (a release delayed by a holiday), and these 6 are left. The report dates in the API give no clear answer: since October 1992, 18 data days (Tuesdays) were federal holidays. The report then used the Monday before (11 times), the holiday itself (4 times), the Friday before (2 times) or the Wednesday after (once).
- Source: the schedule page in the web-archive copy of 14 Dec 2026 (link in entry 10), the 2023 and 2025 copies (links in entry 1), and the API query for every report date since October 1992 that is not a Tuesday: <https://publicreporting.cftc.gov/resource/6dca-aqww.json?%24select=report_date_as_yyyy_mm_dd,count(*)&%24where=report_date_as_yyyy_mm_dd%3E=%271992-10-01%27%20and%20date_extract_dow(report_date_as_yyyy_mm_dd)!=2&%24group=report_date_as_yyyy_mm_dd&%24order=report_date_as_yyyy_mm_dd>
- What cotclock does: the seed has rows for the other 98 releases. For the five starred Mondays it assumes that the data day stays Wednesday, because the star says only that the release is delayed. The six releases have no row: the calendar does not guess. When one of these reports is in a download, `make measure` stops with an error, and `as_of()` keeps returning the report before it: old, but never from the future. The row is added when the API shows the report date. Test: `test_a_row_is_normal_exactly_when_it_follows_the_rule`.
