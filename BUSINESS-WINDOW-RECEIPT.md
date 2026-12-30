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
universal pandas rolling behavior. Candidate slices now skip whole five-business-day weeks in one exact
integer calculation before binary search. An independent day-by-day oracle
checks all seven start weekdays, both directions, and all 366 offsets
across leap-day and year boundaries (10,248 checks). On 20,000 daily dates
with a 366-business-day window and both boundaries included, the complete
slice result matched the previous implementation. Median of three local
CPython 3.12 computations: 1.219 s before, 0.0445 s after (~27.4x). This
measures the receipt algorithm, not pandas execution.

## No-install named-roster review

An approved JSON plan records ordered rows (stable IDs and canonical ISO
dates), business-day offset and explicit closure. A producer supplies the
exact ordered member IDs for every target row and the approved plan's
SHA-256. Review with:

```sh
python -S -B business_window_review.py plan.json candidate.json --require-plan-sha256 APPROVED_PLAN_SHA256
python -S -B -m unittest test_business_window_review
```

The test runs the real CLI against eight actual native captured calendars
(ascending/decreasing, all closure modes) and corresponding corrected
membership, with 23 subprocess decisions: 14 matches, four mismatches,
five unavailable. The native records are obtained from actual rolling
sums that encode the distinct row identities; both pandas releases
produced byte-identical [captures](examples/pandas-business-window-captured.json).
The corrected records apply our tested slice algorithm. A same-count
member substitution and a member-order change are separately rejected.
Missing targets, duplicate member IDs, stale/unapproved plans, and
duplicate JSON keys are unavailable (exit 2), not successful reviews.
Mismatch exits 1; exact membership exits 0. The command is read-only,
bounds inputs to 2 MiB and 10,000 rows and does not infer source identity,
authenticate a producer, or verify numeric aggregation.

Reproduce the captured input using
`python -B examples/pandas-business-window-capture.py` on either release.
