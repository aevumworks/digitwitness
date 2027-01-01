# Check late JSONL keys before accepting a table
A successful result with the correct IDs still may omit an entire column.
[DuckDB issue 31176](https://github.com/duckdb/duckdb/issues/31176) describes
sampling-dependent inference across JSON documents. Here the experiment uses
invented local flat records, six file/row layouts, four read modes, and
DuckDB 1.5.6 and 2.0.1 (48 native calls). In the seven restricted-sample
cases, 1.5.6 reports an input error; 2.0.1 returns all IDs but loses the
late `extra` column and its value. The default 33- and 40-file layouts
also exhibit this difference. Complete sampling and an explicit known
three-column schema pass every respective control (24 calls).

This is a declared flat-table delivery contract, not a general claim about
JSON inference. The useful control is a complete independently approved
source roster rather than simply checking row counts or trusting sample
parameters. The standard-library receipt scans each approved JSONL file,
checks the source digest, unions all literal top-level keys, and compares
row IDs and exact string, integer, boolean or null values. Absent source
keys become null in the *declared table contract*; this does not preserve
the distinction between absent and explicit null after tabular conversion.
Floats, nested values, duplicate keys/IDs and unapproved inputs are outside
this bounded checker. Explicit column types must be chosen independently;
the complete sample is not a proof of all possible type inference.

```sh
python -B json_sampling_native.py
python -S -B -m unittest test_json_schema_roster
```

For your own bounded local JSONL files, make a plan
`{"id_column":"id","files":{"a.jsonl":"<sha256>","b.jsonl":"<sha256>"}}`
with hashes of the original files, and save the actual delivered table as
`{"columns":["id","label","extra"],"rows":[{"id":1,"label":"a","extra":null}]}`.
Run:

```sh
python -S -B json_schema_roster.py plan.json source_dir actual.json --plan-sha256 <approved-plan-sha256>
```

Exit 0 matches; 1 differs; 2 indicates invalid or unavailable evidence.
No source or output writes. The receipt reports missing and extra columns
and wrong/missing/extra row counts. The input files must be trusted ordinary
local files, and the plan must be independently prepared, not reconstructed
from the delivered table.
