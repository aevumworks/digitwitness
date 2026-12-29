# Validate offset components before timestamp normalization

[OpenAI Python #4590](https://github.com/openai/openai-python/issues/4590)
reports invalid minute fields being normalized. We independently exercised
actual OpenAI Python 3.76.1's `_utils._datetime_parse.parse_datetime`, its
`_models.construct_type(datetime)` conversion, and CPython 3.12.16's
`datetime.fromisoformat` on 10,400 literal timestamp lexemes (sign × 26
hours × 100 minute fields × colon/compact = 31,200 entrypoint calls).
No API, model, or real event data was used.

Each entrypoint correctly maps all 5,758 timestamps in our declared
known-offset profile. All three also normalize 3,682 out-of-profile
values (3,680 invalid minute fields and two unknown negative-zero
lexemes); for example `+00:60` becomes `+01:00`. Contrary to a claim in
the issue, the particular CPython runtime here also accepts the invalid
minute fields, so using `fromisoformat` as the validation gate is not
sufficient. The remaining 960 invalid offset combinations are rejected by
the two parsers; the SDK coercion function returns their original strings
instead of raising. An invalid parse is therefore not invariably an
exception in the SDK's permissive model construction.

The independent gate `offset_admission_receipt.admit` accepts an explicit
ASCII timestamp with seconds, up to six fractional digits, `Z` or a known
`+/-HH:MM` or `+/-HHMM` offset. It first validates individual hours and
minutes and calendar/time components before computing the fixed-offset
instant. It rejects negative zero because this profile requires a known
UTC offset, not because all parsers must treat negative zero as invalid.
Compact offsets are an explicit project convention. This is deliberately
narrower than the SDK's accepted datetime inputs (not a general ISO-8601
parser or recommendation to reject numeric epochs everywhere).

`review(raw, observed)` binds the literal source SHA-256, offset minutes,
and UTC instant separately. Once a permissive parser has converted the
raw invalid spelling to a valid instant, the output alone cannot recover
whether it originated from an invalid literal. The source digest is a
supplied evidence binding, not proof of authenticated event provenance.

```sh
python -S -B -m unittest test_offset_admission_receipt
python -m pip install openai==3.76.1
python -B openai_datetime_offset_replay.py
```

See `openai-datetime-offset-observed.json` for the exact native report.

## Try the captured normalization without installing the SDK

```sh
python -S -B try_offset_admission.py
```

This trial binds the original SDK report by byte SHA-256 and uses its
actual normalized output to construct an independent control. Ten real
subprocess checks distinguish the valid literal and compact counterpart,
raw invalid source despite the same normalized output, swapped raw
source hashes despite identical UTC instants, wrong offset, wrong UTC,
missing/duplicate IDs and stale plan bindings. The SDK is not executed in
this trial.

For your own data, retain an independently approved JSON plan of source
literals and stable IDs, e.g. `{"events":[{"id":"a","literal":"2026-01-01T00:00:00+01:00"}]}`,
and its SHA-256 **before** normalization. Supply an observed JSON object
with `plan_sha256` and `events` (each with `id`, `source_sha256`,
`offset_minutes`, `utc`, the explicit UTC ISO string with `+00:00`).

```sh
python -S -B offset_admission_receipt.py plan.json observed.json --require-plan-sha256 APPROVED_SHA256
```

Exit 0 exact, 1 valid evidence differs, 2 invalid/unavailable (including
out-of-profile original timestamp). The CLI accepts neither loss of
raw-source identity nor a correct UTC instant combined with a wrong
original offset. Report only counts/digests; no input files are modified.
This checks supplied evidence, not a cryptographic signature of the
upstream service.
