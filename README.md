**38 of 257 weekly reports:** a backtest that treats each CFTC Commitments of Traders report as public at "report date + 3 days at 15:30 New York time" uses the report before it was public.
<line 1: the number line, already there>

<2 lines: what cotclock is, in plain words, and what question it answers>

## What it does

<4 bullets: cotclock fetch; the seed; sql/01 and sql/02 (known_at, "as of"); make measure>

## How to run it

<one line: what you need (uv)>
<a bash block with 4 commands: uv sync; uv run cotclock fetch --since 2022-01-01; make measure; make check>
<one line: what make check runs; the tests need no download>

## The number

<5 bullets: the data; the same file byte for byte; a fresh fetch gives 38 of 258; weekly reports only; the worst case>
## What is not done

<7 bullets: v0.1 (a dbt mart); v0.2 (scheduled runs in the cloud, a diff between two fetches, a late-report alert);
two fetches put the same rows twice (and what should win); only the Legacy Futures-Only report;
future rows wait for a published schedule; known_at is the scheduled time (BUGS.md entry 8);
the tests never read data/>

## Similar projects

<"To my knowledge, ..." two kinds of tools, in general words; then what cotclock is: small and narrow>

## Data source and terms

<the CFTC; the report and dataset 6dca-aqww on publicreporting.cftc.gov; no API key; data/ is not in the repo;
the fixture and the seed hold CFTC information; the web policy link, its public domain line and its acknowledgement request;
MIT covers the code only; not affiliated with or endorsed by the CFTC; no accuracy guarantee>

## The twice-weekly change

<the two press releases (27 Oct: the plan; 14 Dec: the start date) and a link; what the week-3 code did on a fresh fetch
(make measure stopped; as_of did not leak: only if you ran the COULD of 4.0c part 6); the fix; 10 and 11 seconds>
