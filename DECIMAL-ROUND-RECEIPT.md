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
