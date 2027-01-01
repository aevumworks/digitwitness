# Absolute-tolerance decisions without mixed numeric rounding

[pytest #15833](https://github.com/pytest-dev/pytest/issues/15833)
reports type-dependent exact absolute tolerance comparisons around
2^53. For ordinary finite Python floats and integers, both the intended
integer magnitude and the exact binary64 float rational are available.
Subtracting them in mixed precision can round the difference before the
comparison, even with a zero absolute tolerance.

`within(expected, actual, absolute)` uses exact rational arithmetic with
`float.as_integer_ratio` semantics rather than mixed precision. Its
contract is only `abs(expected - actual) <= absolute`, with nonnegative
finite tolerance, finite binary64 floats, and integers up to 4096 bits.
It is not a drop-in replacement for `pytest.approx`: relative tolerance,
NaN, infinities, arrays, decimal semantics and custom scalar classes are
intentionally outside scope. It cannot recover precision already lost
before a float was supplied.

```python
from absolute_tolerance_receipt import within
n = 2**53
assert not within(float(n), n+1, 0)
assert within(float(n), n+3, 3)
```

Two actual pytest releases (8.4.2 and 9.2.0), each 720 scalar comparisons,
across signed powers of two, float/int expected representations, offsets
and absolute tolerances. Each had 50 false accepts and 6 false rejects;
all integer-expected controls agree. Exact arithmetic independently
establishes the decision, not a conversion to another floating type.

```sh
python -S -B -m unittest test_absolute_tolerance_receipt
python -B absolute_tolerance_native.py
```

[8.4.2](absolute-tolerance-842-observed.json), [9.2.0](absolute-tolerance-920-observed.json).

## Apply to a real captured test result

The independent read-only receipt compares a pinned JSON plan with the
complete ordered roster of actual boolean decisions; exit 0 matches, 1
disagrees, 2 unavailable. For the included three-scenario sample, raw
pytest 9.2.0 decisions include one false accept and one false reject:

```sh
python -S -B absolute_tolerance_receipt.py examples/absolute-tolerance/plan.json examples/absolute-tolerance/pytest-920.json --plan-sha256 7508dcd5600856a77a2172a2cf6bdc479091b21f6d698ceea123aba05dc55e1f
```

Replace `pytest-920.json` with `exact-reference.json` to see the accepted
control. No source or capture is changed and no package is needed for the
review itself.

## Compare actual JUnit testcase identities, not pass counts

A native pytest report and the exact-reference report each contain two
passing tests and one failure. The passing testcase identities differ:
near 2^53 the native assertion accepts the one-unit error and rejects the
three-unit boundary case. The JUnit receipt recomputes the approved
numeric predicate and associates each result with its planned testcase
name and selected class. It rejects missing, duplicated, skipped or errored
selected testcases as unavailable instead of counting them as comparisons.
Unrelated classes are counted separately.

```sh
python -B absolute_tolerance_junit_native.py --reports new-demo-reports
python -S -B absolute_tolerance_junit.py examples/absolute-tolerance/plan.json new-demo-reports/native.xml --plan-sha256 7508dcd5600856a77a2172a2cf6bdc479091b21f6d698ceea123aba05dc55e1f --classname test_measurements
```

The first command requires pytest and generates four ordinary actual JUnit
reports in a new directory. The second is read-only and requires no
pytest. Exit 1 identifies both incorrect decision identities; use
`exact.xml` for exit 0, `skipped.xml` or `deselected.xml` for exit 2.
Both releases 8.4.2 and 9.2.0 produced the same conclusions on the four
actual reports. A deliberately skipped or deselected report can exit
successfully yet lack the required evidence.

Scope: known single numeric-assertion tests named `test_measurement[ID]`
(or an explicitly selected method); an arbitrary failure may instead have
unrelated causes and must not be interpreted as a numeric decision by
this narrow adapter. Ordinary local JUnit XML only; no hostile-input,
framework compatibility, or overall test coverage claim. Native captures
summarize only testcase decisions, omitting variable report timing,
filesystem paths and host metadata.

[8.4.2 JUnit observation](absolute-junit-842-observed.json) ·
[9.2.0 JUnit observation](absolute-junit-920-observed.json).
