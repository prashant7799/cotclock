# How often a naive release rule looks ahead

**38 of 257 weekly reports:** a backtest that treats each CFTC Commitments of Traders report as public at "report date + 3 days at 15:30 New York time" uses the report before it was public.

- Data: Legacy Futures-Only report, report dates 2022-01-04 to 2026-12-01 (257 weekly reports).
- Real release times: `seeds/release_calendar.csv`, the active row of each report date.
- The naive rule is late in 0 weeks and right in 219 weeks.
- Worst case: the report of 2025-09-30. Naive: Fri 03 Oct 2025 15:30 EDT. Real: Wed 19 Nov 2025 15:30 EST. 1129 hours (47 d 1 h) early.

## Every week where the naive rule is early

| report date | naive rule | real release | hours early |
|---|---|---|---|
| 2022-11-08 | Fri 11 Nov 2022 15:30 EST | Mon 14 Nov 2022 15:30 EST | 72 |
| 2022-11-22 | Fri 25 Nov 2022 15:30 EST | Mon 28 Nov 2022 15:30 EST | 72 |
| 2023-01-31 | Fri 03 Feb 2023 15:30 EST | Fri 24 Feb 2023 15:30 EST | 504 |
| 2023-02-07 | Fri 10 Feb 2023 15:30 EST | Fri 03 Mar 2023 15:30 EST | 504 |
| 2023-02-14 | Fri 17 Feb 2023 15:30 EST | Wed 08 Mar 2023 15:30 EST | 456 |
| 2023-02-21 | Fri 24 Feb 2023 15:30 EST | Fri 10 Mar 2023 15:30 EST | 336 |
| 2023-02-28 | Fri 03 Mar 2023 15:30 EST | Tue 14 Mar 2023 15:30 EDT | 263 |
| 2023-03-07 | Fri 10 Mar 2023 15:30 EST | Thu 16 Mar 2023 15:30 EDT | 143 |
| 2023-03-14 | Fri 17 Mar 2023 15:30 EDT | Tue 21 Mar 2023 15:30 EDT | 96 |
| 2023-07-03 | Thu 06 Jul 2023 15:30 EDT | Fri 07 Jul 2023 15:30 EDT | 24 |
| 2023-11-07 | Fri 10 Nov 2023 15:30 EST | Mon 13 Nov 2023 15:30 EST | 72 |
| 2023-11-21 | Fri 24 Nov 2023 15:30 EST | Mon 27 Nov 2023 15:30 EST | 72 |
| 2024-06-18 | Fri 21 Jun 2024 15:30 EDT | Mon 24 Jun 2024 15:30 EDT | 72 |
| 2024-07-02 | Fri 05 Jul 2024 15:30 EDT | Mon 08 Jul 2024 15:30 EDT | 72 |
| 2024-11-26 | Fri 29 Nov 2024 15:30 EST | Mon 02 Dec 2024 15:30 EST | 72 |
| 2024-12-24 | Fri 27 Dec 2024 15:30 EST | Mon 30 Dec 2024 15:30 EST | 72 |
| 2024-12-31 | Fri 03 Jan 2025 15:30 EST | Mon 06 Jan 2025 15:30 EST | 72 |
| 2025-01-07 | Fri 10 Jan 2025 15:30 EST | Mon 13 Jan 2025 15:30 EST | 72 |
| 2025-06-17 | Fri 20 Jun 2025 15:30 EDT | Mon 23 Jun 2025 15:30 EDT | 72 |
| 2025-07-01 | Fri 04 Jul 2025 15:30 EDT | Mon 07 Jul 2025 15:30 EDT | 72 |
| 2025-09-30 | Fri 03 Oct 2025 15:30 EDT | Wed 19 Nov 2025 15:30 EST | 1129 |
| 2025-10-07 | Fri 10 Oct 2025 15:30 EDT | Fri 21 Nov 2025 15:30 EST | 1009 |
| 2025-10-14 | Fri 17 Oct 2025 15:30 EDT | Tue 25 Nov 2025 15:30 EST | 937 |
| 2025-10-21 | Fri 24 Oct 2025 15:30 EDT | Tue 02 Dec 2025 15:30 EST | 937 |
| 2025-10-28 | Fri 31 Oct 2025 15:30 EDT | Fri 05 Dec 2025 15:30 EST | 841 |
| 2025-11-04 | Fri 07 Nov 2025 15:30 EST | Tue 09 Dec 2025 15:30 EST | 768 |
| 2025-11-10 | Thu 13 Nov 2025 15:30 EST | Wed 10 Dec 2025 15:30 EST | 648 |
| 2025-11-18 | Fri 21 Nov 2025 15:30 EST | Fri 12 Dec 2025 15:30 EST | 504 |
| 2025-11-25 | Fri 28 Nov 2025 15:30 EST | Mon 15 Dec 2025 15:30 EST | 408 |
| 2025-12-02 | Fri 05 Dec 2025 15:30 EST | Wed 17 Dec 2025 15:30 EST | 288 |
| 2025-12-09 | Fri 12 Dec 2025 15:30 EST | Fri 19 Dec 2025 15:30 EST | 168 |
| 2025-12-16 | Fri 19 Dec 2025 15:30 EST | Tue 23 Dec 2025 15:30 EST | 96 |
| 2025-12-23 | Fri 26 Dec 2025 15:30 EST | Wed 31 Dec 2025 15:30 EST | 120 |
| 2025-12-30 | Fri 02 Jan 2026 15:30 EST | Mon 05 Jan 2026 15:30 EST | 72 |
| 2026-06-16 | Fri 19 Jun 2026 15:30 EDT | Mon 22 Jun 2026 15:30 EDT | 72 |
| 2026-06-30 | Fri 03 Jul 2026 15:30 EDT | Mon 06 Jul 2026 15:30 EDT | 72 |
| 2026-11-10 | Fri 13 Nov 2026 15:30 EST | Mon 16 Nov 2026 15:30 EST | 72 |
| 2026-11-24 | Fri 27 Nov 2026 15:30 EST | Mon 30 Nov 2026 15:30 EST | 72 |

Made by `make measure` from `sql/03_naive_vs_real.sql`. The same data gives the same file.
