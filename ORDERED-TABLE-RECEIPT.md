# A Parquet delivery can preserve every row and add an unexpected column

[Polars #31924](https://github.com/pola-rs/polars/issues/31924) describes how a `maintain_order` keyword is interpreted as a named expression in `select`, `with_columns` and `agg`, rather than an ordering option. An intentional boolean data column is valid, so a blanket ban on that name is not a correct acceptance rule.

Approve an explicit ordered column roster, supported nonnull scalar kinds, unique stable key and ordered values. Verify independently captured rows and schema rather than rely on a successful export. Extra or missing columns, changed kind, key order, membership and shared compatible cell values are separate findings. Supported kinds: `string` (ordinary/large UTF-8), `int64`, `bool`. No nulls, nested data, or implicit casting in this narrow receipt. Missing key or duplicate key prevents definitive keyed value comparison. All input bytes remain unchanged.

```json
{"key":"a","columns":[{"name":"a","kind":"string"},{"name":"b","kind":"int64"}],"rows":[["x",3],["y",8]]}
```

A captured JSON observation omits `key` but uses the same `columns` and `rows` shape. For an actual ordinary trusted local Parquet artifact the optional PyArrow reader captures these directly from a bounded immutable byte snapshot, checking schema before materializing values. This is not a general validator for arbitrary hostile files, nor a requirement that every data pipeline use this particular row order.

```sh
python -S -B ordered_table_receipt.py plan.json actual.json --plan-sha256 APPROVED_SHA256
python -B ordered_table_parquet.py plan.json delivery.parquet --plan-sha256 APPROVED_SHA256
```

Exit 0 all approved invariants match, 1 discrepancy, 2 unavailable. The JSON receipt needs no packages. The native adapter requires PyArrow and checks selected semantic string/int64/bool kinds, not arbitrary schema metadata or compression.

Actual Polars 1.44.2 and 2.2.0 each wrote 18 small Parquet tables using three methods, three input key orders and true/false named arguments. Independent PyArrow 25.0.1 reopened each file: identical data and row order, 18 unapproved extra-column mismatches and 18 explicit intentional-column passes. Three independently reversed row controls retained equal schema, membership and keyed values but failed row order. Thus 39 receipts per version. Direct Parquet CLI exercised 1/0/2 without modifying inputs. This demonstrates documented named-expression semantics versus an independently approved delivery contract, not a Polars bug.

```sh
python -m pip install polars==2.2.0 pyarrow==25.0.1
python -B ordered_table_native.py
python -S -B -m unittest test_ordered_table_receipt
```

[1.44.2](ordered-table-1442.json), [2.2.0](ordered-table-220.json).
