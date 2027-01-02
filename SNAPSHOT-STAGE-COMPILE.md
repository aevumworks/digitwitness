# Compile snapshot stages without rebinding physical columns

The [existing snapshot receipt](SNAPSHOT-STAGE-RECEIPT.md) diagnoses
simultaneous expressions reading the wrong previous value. Disabling
Polars projection clustering is one tested workaround. This small
alternative retains the default optimizer settings: assign each new
column value a unique physical name, construct each expression against
the previous stage's bindings, then restore public names in the final
projection.

It accepts only the existing explicit bounded integer/null stage
language (literal, column, offset, add). No general SQL or arbitrary
Polars expressions are compiled. All initial columns are Int64 and
literal nulls are typed Int64. A plan is checked for bounded input and
intermediate values by the existing independent row oracle. Execution
is separately checked against that oracle before writing the output.
This verification is deliberately not an unverified fast-path or a
claim that the native optimizer is universally correct.

```json
{"rows":[{"a":1,"b":10}],"stages":[{"c":["literal",0]},{"a":["offset","a",1],"b":["column","a"],"c":["add","c","b"]}]}
```

```sh
python -m pip install polars==2.2.0
python -B snapshot_stage_compile.py approved.json delivered.json \
  --plan-sha256 APPROVED_DIGEST
python -S -B snapshot_stage_receipt.py approved.json delivered.json
```

The result is an ordered row array with a=2, b=1 and c=10. The source
plan is pinned; the new destination is opened exclusively only after
the independent receipt accepts the actual collected rows. Existing
destinations are refused. Readback checks the written bytes. A failed
physical write may leave a partial new file, never a verified delivery.
No input is rewritten. Exit 0 confirms verified output, 2 is unavailable
or refused. Local stable files only, 4 MiB input/output budget.

## Local real-runtime validation

Two actual runtimes, Polars 1.37.1 and 2.2.0, each ran 168 queries per
path (auto and streaming). Cases include reordered simultaneous
expressions, Unicode names, generated-name collisions, nulls, and
seeded repeated stages. Default 1.37.1 had zero mismatches; default
2.2.0 had 120 mismatches. Both disabled clustering and the unique
binding compiler with default settings matched the oracle in every
case. There were five actual file deliveries per runtime; existing
destinations were refused and source/output bytes stayed unchanged.

This is correctness evidence for the selected language, not a speed
benchmark or a claim about all Polars dtypes, expressions or pipelines.
[1.37.1 capture](snapshot-compile-1371-observed.json) ·
[2.2.0 capture](snapshot-compile-220-observed.json).

```sh
python -B snapshot_stage_compile_native.py
python -S -B -m unittest test_snapshot_stage_compile test_snapshot_stage_receipt
```
