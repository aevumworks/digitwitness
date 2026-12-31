# Fixed-scale decimal rounding receipt

Rounding high-precision data should retain the explicitly approved decimal scale, order, nulls, and policy. The reviewer uses integer quotient/remainder arithmetic, never float or Arrow. It accepts decimal coefficients as strings so JSON consumers cannot silently round them.

```json
{"precision":7,"scale":2,"ndigits":1,"mode":"half_to_even","coefficients":["-135","-125","125","135",null]}
```

At scale 2 these represent -1.35, -1.25, 1.25, 1.35 and null. An independently captured output with the original scale is `["-140","-120","120","140",null]`. Store the approved plan beforehand and pin its exact SHA-256; capture the receiver's actual coefficient list (not a regenerated expected list).

```sh
python -S -B decimal_round_receipt.py plan.json observed.json --plan-sha256 APPROVED_SHA256
python -S -B -m unittest test_decimal_round_receipt
```

Exit 0: match; 1: mismatch; 2: invalid or unavailable evidence. Only nonnegative scales up to precision 76, fractional-digit reduction, seven explicit modes, and results within the declared precision are supported. Negative zero is not represented. Observed coefficients must be extracted at the approved scale; the independent reviewer cannot authenticate that an observation came from a particular engine. This is not a replacement for an accounting rounding policy.

## Native experiment

In each of PyArrow 25.0.1 and 27.0.0, 1,162 actual array rounding calls covered 42,994 rows (including nulls). Integer and independent Python Decimal oracles agreed on every row. Each version disagreed on 1,526 rows across 133 calls; all disagreements occurred in decimal256 scale 74, while the remaining tested precision/scale combinations agreed. This is bounded evidence, not a claim about all decimal operations. The experiment was motivated by [Arrow's decimal arithmetic discussion](https://github.com/apache/arrow/issues/56499); no upstream changes were made. It tests ordinary rounding outputs only, not the issue's unsafe cast or internals.

```sh
python -m pip install pyarrow==27.0.0 numpy==2.3.5
python -B decimal_round_replay.py
```

The versioned JSON captures record counts by precision/scale/mode and representative exact coefficient differences. The offline tests pin their bytes and independently verify the example discrepancies.

## Produce a correct Arrow array without invoking native decimal rounding

For this explicit fixed-scale policy, the optional `round_array` adapter
accepts a settled Decimal128/Decimal256 Arrow Array or ChunkedArray.
It extracts exact coefficients using Decimal tuples (not ambient Decimal
arithmetic), applies the reviewed integer quotient/remainder logic,
and constructs a new Arrow array of the original precision and scale.
Nulls, row order and chunk lengths are retained. It refuses unsupported
types, negative scales, invalid rounding policy and precision overflow,
rather than silently rounding or truncating a coefficient.

```python
from decimal_round_array import round_array

# arrow_column is a trusted, settled PyArrow decimal Array/ChunkedArray.
result = round_array(arrow_column, ndigits=2, mode="half_to_even")
```

This is a bounded (100,000 rows) correctness-first Python option, not a
vectorized performance replacement or a financial-policy recommendation.
Negative zero is not represented. Source arrays are not modified.
The adapter is independent of Arrow's native round kernel; the existing
native replay now compares its output against the independent Decimal
oracle in every one of the 2,324 actual array calls across PyArrow
25.0.1 and 27.0.0 (85,988 rows including nulls), with exact original
type preserved. The original native-kernel discrepancies remain recorded
unchanged. In each version, 16 additional actual Array/ChunkedArray
checks at four ambient Decimal precision settings pass, including empty
chunks; non-decimal and overflow cases are refused.

```sh
python -S -B -m unittest test_decimal_round_array test_decimal_round_receipt
python -B decimal_round_array_native_checks.py
python -B decimal_round_replay.py
```
