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
