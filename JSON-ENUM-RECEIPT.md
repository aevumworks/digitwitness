# Tool schema numeric enum values can change without changing array length

The allowed literal list in a JSON tool declaration can preserve its
structure and length through a parser/serializer, but the actual numeric
values may round, underflow or turn into null. A current
[OpenAI Go SDK report](https://github.com/openai/openai-go/issues/1484)
motivates this independent, smaller data-only control. It is **not** a
reproduction of that SDK's implementation or its proposed patch.

Actual Node 24.24.0 parsed and serialized an original fictional nested
tool declaration with two scalar arrays, 16 entries total. Ordinary
JSON.parse/JSON.stringify changed six numeric entries, including a
large integer, large negative integer, unsigned-64 boundary, high
precision fraction, underflow, and overflow. The strings, booleans and
null were unchanged. Preserving the original number tokens using the
native reviver source text and JSON.rawJSON in this authored diagnostic
fixture kept all 16 entries exact. No SDK, model, API call or tool execution.

## Receipt for a specific handoff

```sh
python -S -B json_enum_receipt.py approved.json received.json \
  --require-approved-sha256 APPROVED_DIGEST \
  --pointer /parameters/properties/id/enum
```

Select literal JSON pointers to the arrays you care about (RFC 6901
escaping for `/` and `~`). Pin the approved original bytes independently
of the receiver. The dependency-free checker compares exact decimal
numeric values and scalar types, with ordered array positions. Equivalent
numeric spellings such as 42.00 and 4.2e1 agree; boolean true, string
"1" and numeric 1 do not. It reports only selected pointers, counts
and changed indices, not the actual scalar values. It refuses duplicate
JSON keys, invalid source pointers and unsupported reference arrays.
A missing or unsupported received array is a mismatch with explicit
unavailable state, never a pass. Exit 0 all selected arrays agree;
1 difference/unavailable array in otherwise readable input; 2 invalid
input or wrong approved digest.

Scope: exact ordered scalar arrays in trusted local JSON, at most 32
pointers, 4,096 entries per array and 4 MiB per document. No reference
resolution, schema validation, semantic enum equivalence (order may be
irrelevant in schemas), tool execution, signed-zero policy, or repair.
The CLI does not transform inputs or trust any consumer's numeric parser.

Native replay and tests:

```sh
python -B json_enum_replay.py
python -B -m unittest test_json_enum_receipt -v
```

[Recorded native evidence](observed-json-enum.json).
