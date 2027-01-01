# Exact equal-width bins without floating range overflow

Binning finite measurements can fail when the range is extremely wide
or neighboring representable values are extremely close together.
[pandas issue #73420](https://github.com/pandas-dev/pandas/issues/73420)
motivated an independent numerical contract rather than a replacement
for pandas' inferred intervals.

## Explicit rule

For an independently approved roster of finite binary64 values, let
`lo` and `hi` be its minimum and maximum. Define `n` equal-width bins
over that **exact real interval**, left-closed and right-open except
that the final bin includes `hi`. The bin label of each value is:

```
min(n - 1, floor(n * (value - lo) / (hi - lo)))
```

Compute this using integer multiples of the smallest positive binary64
subnormal (2^-1074), not floating endpoint arithmetic. Intermediate
conceptual bin edges need not be representable as binary64 floats. The
result is an assignment and count roster, not a set of rounded floating
edges. Constant ranges are explicitly unavailable because choosing an
expanded range is a separate scientific policy. Nonfinite inputs,
missing values and unsupported data types are also refused. This is
not a drop-in replacement for `pandas.cut`: its inferred endpoints
and right-closed policy differ.

```python
from equal_width_binary64 import assign
assert assign([-1e308, 0.0, 1e308], 2) == [0, 1, 1]
```

## Actual native comparison

Pandas 2.2.3 and 3.0.0 with NumPy 2.3.5, 36 native numerical cases per version (nine fictional
value rosters and four bin counts). Pandas inferred `cut` returned
normally in 11 cases; three of those silently omitted finite inputs.
The other 25 cases raised errors in each version. NumPy inferred histogram returned
nine times (all nine histograms matched the independent left-closed
exact counts), and raised errors 27 times. Both tested Pandas versions recorded identical observations in every case. The exact classifier assigns
all values in 32 nonconstant domains and declines the four constant
domains. These are selected boundary cases, not population failure
rates; pandas labels are not judged against the different endpoint rule.

[Pandas 2.2.3 native capture](equal-width-binary64-observed.json), SHA-256
`f51d61c79fec5433a0f7e1b304155466ff196f59057843c0292f62a7ffdf964b`.
[Pandas 3.0.0 native capture](equal-width-binary64-pandas3-observed.json), SHA-256
`83d59d78953d2aa82d452b7c5df01d74b80d0cfff6b07b5e581a5b8d5632281b`.
A second independent `fractions.Fraction` oracle tests 23,400 labels
from seeded mixed exponent rosters and six bin counts; every label
matched the integer implementation.

```sh
python -S -B -m unittest test_equal_width_binary64
python -m pip install numpy==2.3.5 pandas==2.2.3
python -B equal_width_binary64_replay.py
# In a separate environment with pandas==3.0.0, run the same replay.
```

## Local throughput control

For 100,000 generated finite binary64 values spanning mixed exponents
and 128 bins, three computations of each method produced the same
ordered-label SHA-256
`21c9421c417a6422ff69ef7403543f5a6920760190da682a619a2d729fdd6e13`.
Median elapsed computation time was 0.144 s for scaled integers and
0.990 s for the independent Fraction implementation on the measured
Linux/Python 3.12 environment (about 6.9× faster). This is a local
comparison against the exact oracle, not a NumPy or pandas speed
claim or guarantee.

```sh
python -S -B equal_width_binary64_benchmark.py
```

## Use a pinned input plan

Represent original binary64 values by their canonical Python
`float.hex()` strings. A plan contains `values` (ordered strings) and
`bins` (integer). Pin the plan's SHA-256 independently.

```sh
python -S -B equal_width_binary64.py approved.json --require-plan-sha256 APPROVED_SHA256
python -S -B equal_width_binary64.py approved.json --require-plan-sha256 APPROVED_SHA256 --observed labels.json
```

The first command emits exact ordered labels and counts; the second
checks an actual delivered integer-label array against the plan.
A same-count permutation still fails. Exit 0 matches or produces an
assignment, 1 is observed mismatch, 2 is unavailable. Budgets: 100,000
samples, 4,096 bins and 4 MiB per JSON file. No input file is modified.
