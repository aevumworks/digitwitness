# Calendar-window membership can depend on traversal direction

The [public pandas issue #73387](https://github.com/pandas-dev/pandas/issues/73387)
reports a decreasing daily index whose far boundary is lost for
`VariableOffsetWindowIndexer` and a BusinessDay offset. We reproduced
it independently on released pandas 2.2.3 and 3.1.2; no upstream change
is submitted.

An exact, dependency-free receipt computes half-open positional slices
for unique, strictly monotone ISO calendar dates, positive weekday-only
offsets from 1 to 366, and an explicit closure. It rejects an unordered,
duplicate or noncanonical date sequence. It is a restricted date-level
profile: no intraday time, timezone, DST, custom holidays, ambiguous
timestamps, missing date values or duplicate dates. Gaps in observations are
allowed. Saturdays and Sundays may be observations but are skipped when
stepping the business-day offset.

```python
from business_window_receipt import window_bounds
dates = ["2020-01-08", "2020-01-07", "2020-01-06"]
print(window_bounds(dates, 1, "both"))
# [(0, 1), (0, 2), (1, 3)]
```

The closure is relative to traversal order: "left" includes the far
offset boundary, "right" includes the current observation. Consequently
a descending sequence can include earlier *positions* with later
calendar dates. It is not a causal forecasting or trading policy.

## Reproduce with native pandas

```sh
python -S -B -m unittest test_business_window_receipt
python -m pip install pandas==2.2.3
python -B examples/pandas-business-window-replay.py
# Separately repeat with pandas==3.1.2 in an isolated environment.
```

The same 51 dense/sparse calendars, both orders, three offsets and four
closure choices are used for each release. The native pandas rolling
sum uses exact powers-of-two row IDs, small enough for precise binary64
representation. This exposes actual membership, not just count or
ordinary totals. The independent enumerative oracle uses calendar
weekday lists and direct inclusion; it does not call pandas or the
candidate binary search.

| Native release | Series runs | Rolling windows | Native mismatches | Candidate mismatches |
| --- | ---: | ---: | ---: | ---: |
| 2.2.3 | 1,224 | 8,640 | 906 | 0 |
| 3.1.2 | 1,224 | 8,640 | 906 | 0 |

Every native mismatch occurs in descending order with left/both closure
in this controlled experiment. Other selected cases match. Full reports:
[2.2.3](examples/pandas-business-window-2.2.3.json),
[3.1.2](examples/pandas-business-window-3.1.2.json).
These are synthetic date-level cases, not market data or a claim of
universal pandas rolling behavior. Candidate slices are computed by
business-day stepping and binary search; no speedup is claimed.
