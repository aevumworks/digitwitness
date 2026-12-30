# Exact nanosecond window membership without shifting either endpoint

The existing [business-day receipt](BUSINESS-WINDOW-RECEIPT.md) is day-level
only. This separate tool checks row membership at an independently
calculated, **ordinary representable** nanosecond far boundary, without
adding or subtracting a nanosecond. It does not compute a business
calendar, time zone, DST, or offset itself. It works for a strictly
monotone index, one final window, and each of the four closure modes.

The local plan stores timestamps as canonical decimal strings, avoiding
JSON number rounding. For example:

```json
{"index_ns":["9223372036854775806","9223285636854775807"],"boundary_ns":"9223372036854775807","direction":-1,"closed":"both"}
```

An independently observed ordered list of zero-based source positions,
for example `[1]`, is stored separately. The expected output here is
`[0,1]`. Run with Python 3.10+, no runtime packages:

```sh
python -S -B ns_window_receipt.py approved-plan.json observed-rows.json --require-plan-sha256 PLAN_SHA256
```

Exit 0 matches, 1 reports missing/unexpected rows, 2 is unavailable or
unsupported. Valid ordinary ns integers are −9223372036854775807 through
9223372036854775807; the NaT sentinel is excluded. `left` closes the far
boundary and `right` closes the current observation in traversal order.
This is an explicit-boundary membership receipt, not a production rolling
implementation or a patch for calendar arithmetic.

## Review captured observations, no pandas installation

```sh
python -S -B ns_window_captured_review.py
```

This independently checks the expected membership of the 160 pinned
native observations and compares the same case roster across versions.
It reports eight cases changing from incorrect row membership to a bounds
error, without treating an error as an empty result. It does not run
pandas or claim that the captured observations are fresh. Exit 0 means the
comparison report was produced; individual outcomes remain in the report.

## Actual native comparisons

[pandas issue #73387](https://github.com/pandas-dev/pandas/issues/73387)
already reports the descending exact-boundary loss. The inspected main
[source snapshot](https://github.com/pandas-dev/pandas/blob/359127de8d6d03cc9113efa5d305a09d467d7831/pandas/core/indexers/objects.py#L363-L376)
still subtracts a nanosecond on the closed far endpoint before the
strict direction-specific comparison. The snapshot was read, not built.

Actual pandas 2.2.3 and 3.1.2, NumPy 2.3.5: ten indexes × Day/BusinessDay
× four closure modes, 80 cases per version. We check every intermediate
scalar offset and the actual full bound call. The earliest row is handled
separately by the native implementation; earlier invalid offset rows in
the loop are not attributed to endpoint comparison.

| Native outcome | 2.2.3 | 3.1.2 |
| --- | ---: | ---: |
| Exact final membership | 36 | 36 |
| Different final membership | 20 | 12 |
| Earlier scalar offset not representable | 24 | 24 |
| Bounds error despite representable loop offsets | 0 | 8 |

At an ordinary descending weekday boundary with rows `[b+1,b,b−1,b−D]`,
both versions and both offsets return only row `[3]` for `both`, whereas
the independent interval contains `[1,2,3]`. The `right` window returns
`[2,3]`, so closing the far boundary incorrectly loses an interior row.

For the isolated two-row minimum-boundary cases, all offset calculations
used by the native loop are representable. The actual scalar probe
`Timestamp.min - Nano(1)` yields NaT in 2.2.3 but raises
`OutOfBoundsDatetime` in 3.1.2. Native closed-far windows omit required
members or raise respectively. At the maximum-boundary descending
cases, the current subtract-one approach drops the exact/inside row;
`Timestamp.max + Nano(1)` raises in both releases. Thus a direction-aware
sign change alone would create a nonrepresentable intermediate at the
high endpoint. Direct comparison avoids that intermediate altogether.

The exact-date initial row/offset control is separate from the endpoint
result. We do not claim the independent comparator resolves earlier
BusinessDay/Day arithmetic failures, or that upstream accepts these tests
as a complete fix.

```sh
python -m pip install numpy==2.3.5 pandas==2.2.3
python -B ns_window_replay.py
python -S -B -m unittest test_ns_window_receipt
```

Repeat separately with pandas 3.1.2. [2.2.3 observations](ns-window-223-observed.json)
and [3.1.2 observations](ns-window-312-observed.json) include each original
index, explicit final boundary, scalar offset error rows and native
membership or error. Native CI compares these against fresh runs.
