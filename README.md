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
