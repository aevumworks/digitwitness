# Verify simultaneous column expressions against their input snapshot

[Polars #31958](https://github.com/pola-rs/polars/issues/31958) reports
that default projection clustering can make one expression read an
already-replaced column rather than the stage's original input.

Actual Polars 1.44.2 and 2.2.0 each ran 96 synthetic queries:
4 separate sets of column names, 2 integer offsets, 6 permutations
of simultaneous expressions, 2 collection engines (auto and
streaming). Each includes four rows with positive/negative integers
and nulls. All 96 default results per version differed from the
independent row-snapshot oracle. All 96 controls disabling only
`cluster_with_columns` matched, including original-column reads and
null handling. The exact captures contain a representative
mismatch and a digest of all observed cases. This is an ordinary
data correctness study, not a general optimizer validation.

For an independently approved, ordered set of simultaneous stages
over bounded integer/null rows, write a plan such as:

```json
{"rows":[{"x":1}],"stages":[{"x":["offset","x",1],"old":["column","x"]}]}
```

A delivered JSON row array should be `[{"x":2,"old":1}]`, not
`[{"x":2,"old":2}]`. Compare the actual file without Polars:

```sh
python -S -B snapshot_stage_receipt.py plan.json output.json
```

Each stage reads only its input snapshot. The deliberately small
language supports literal integers/null, column copy, integer
offset, and two-column addition with null propagation. Unknown
or same-stage newly introduced input names, booleans, overflow
outside the declared integer budget, and unsupported expressions
are unavailable rather than guessed. The tool checks row order,
named column membership and exact typed values; it does not
infer a general SQL/Polars plan, validate dtypes or reorder data.
Files are read-only. Exit 0 matches, 1 differs, 2 unavailable.

```sh
python -B snapshot_stage_native.py
python -S -B -m unittest test_snapshot_stage_receipt
```

[1.44.2 actual summary](snapshot-stage-144.json) ·
[2.2.0 actual summary](snapshot-stage-22.json).
