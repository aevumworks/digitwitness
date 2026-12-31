# Verify duration units after JSON delivery

A successfully serialized duration may be numerically wrong even when its
field name and type are correct. An independent source specifies integer
microseconds, row IDs and the required unit (seconds or milliseconds).

## Native evidence on ordinary durations

[Pydantic #14731](https://github.com/pydantic/pydantic/issues/14731)
reports a milliseconds scaling error for timedelta subclasses.
Our synthetic study evaluated Pydantic 2.13.4 and 2.14.4 with pandas
2.2.3, twelve ordinary positive, negative and zero durations per route,
three constructors (builtin, simple subclass, pandas Timedelta), two
serialization routes (adapter and model), and both numeric units.

There were 144 serialized values per version. All builtin controls
matched. Nonzero subclass and pandas milliseconds values were 1,000,000
times too small in 44 observations per version. Two pandas seconds
values per route also differed from the exact binary64 target; those are
separate numerical discrepancies, not a scaling claim. Two hours became
7.2 instead of 7,200,000 milliseconds for the subclass paths.

This uses ordinary durations within one day, not extreme integer
boundaries. The collector retains the parsed binary64 values from the
native JSON and writes a batch JSON artifact; it does not preserve
the producer's original number lexeme.

## No-install captured trial

```sh
python -S -B try_duration_unit.py
```

Two pinned captures contain actual native JSON number tokens emitted by
Pydantic, copied without a float parse/reformat step. Each version includes
eight native cases (two units, builtin/subclass, two API routes) and four
deliberate receiver controls: missing, reordered, duplicate row, wrong
approval pin. The trial invokes the real receipt in a clean interpreter
with no third-party dependencies and verifies input bytes remain unchanged.
It does not rerun the native serializer; both native captures are generated
and byte-compared separately in CI using `duration_unit_capture.py`.

## Apply the pure-Python receipt

Approve the source independently:
```json
{"unit":"milliseconds","rows":[{"id":"clip","microseconds":7200000000}]}
```

The receiving JSON must have the explicit shape:
```json
{"rows":[{"id":"clip","duration":7200000.0}]}
```

```sh
python -S -B duration_unit_receipt.py approved.json received.json --require-approved-sha256 APPROVED_SHA256
```

The comparator derives the correctly rounded binary64 target from the
exact integer ratio. It checks ordered IDs and the numeric result. It
does not regard different decimal representations that round to the
same binary64 value as different. This is a binary64 contract, not
arbitrary-decimal equality. Source durations are limited to ±365 days,
10,000 rows and 4 MiB per file. Strings, duplicate object members,
nonfinite values and invalid shapes are unavailable. Exit 0 = match,
1 = different, 2 = unavailable. Input files are unchanged.

Native replay:
```sh
python -S -B -m unittest test_duration_unit_receipt
python -B duration_unit_replay.py
```
