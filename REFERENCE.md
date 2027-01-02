# DigitWitness

[Compile simultaneous column stages](SNAPSHOT-STAGE-COMPILE.md): preserve original column bindings with default Polars optimizer settings and validate the actual output.

**The screen and accessible name can agree on the wrong number. Where did
the number first change?**

DigitWitness compares five observations of a localized numeric widget:
the intended exact decimal, the typed formatter argument, the formatter's
parts, the text assembled by the visible layer, and the accessible name.
The first observed divergence is more actionable than a final string
inequality. This is a diagnostic tool, not another UI component or parser.

## Check a grouped CSV delivery in under a minute

Have a CSV export with group totals that look right? Run this independent
fictional-data trial with Python 3.10+; no packages, network, or setup
required after cloning.

```sh
git clone https://github.com/aevumworks/digitwitness.git
cd digitwitness
python -S -B try_group_delivery.py
```

Eleven CLI checks demonstrate overflow, missing and duplicate member
identities, incorrect null sums, exact text IDs and refused overwrites.
In particular, **wrong_members_aggregate_passes** returns 0 while
**wrong_members_detected** returns 1. No files outside the temporary
trial workspace are modified. Use [the real-data receipt](#verify-the-members-not-just-the-sums)
with your independently observed membership CSV when ready.

**Complete category report:** `python -S -B try_categorical_roster.py` distinguishes missing groups from measured zero totals without pandas. [Guide](CATEGORICAL-ROSTER-RECEIPT.md).

For group-wise state changes, [verify boolean/null transitions](GROUPED-BOOLEAN-DIFF.md) from independently approved source order, without pandas.

**Timestamp QA:** [Try the captured invalid-offset normalization](OFFSET-ADMISSION-RECEIPT.md#try-the-captured-normalization-without-installing-the-sdk) using Python only.

**Calendar step migration:** [Compare approved start/end instants](CALENDAR-STEP-RECEIPT.md) and replay pandas 2.2.3 vs 3.1.2 Day offset changes across daylight-saving transitions.

**Calendar rolling QA:** [Check the exact membership of decreasing business-day windows](BUSINESS-WINDOW-RECEIPT.md), tested on two real pandas releases. For explicitly known nanosecond boundaries, [review exact final-window membership](NS-WINDOW-RECEIPT.md) without moving either endpoint. Run `python -S -B ns_window_captured_review.py` for a dependency-free comparison of both pinned native captures.

**Array comparison QA:** [Check history-dependent mixed-dtype comparisons](NUMPY-COMPARISON-ORDER.md) with explicit numeric and Boolean contracts. Try the captured cases with `python -S -B try_numpy_comparison_order.py` (no NumPy installation needed).

**Arrow struct QA:** [Verify exact field names and nullable int64 values](ARROW-STRUCT-IDENTITY.md). Run `python -S -B try_arrow_struct_identity.py` without Arrow installed.

**Arrow snapshot QA:** [Check actual source-buffer independence](ARROW-SNAPSHOT-OWNERSHIP.md). Run `python -S -B try_arrow_snapshot_ownership.py` without Arrow installed.

**Sparse array QA:** [Verify stored positions, explicit fill values and slice shape](SPARSE-SLICE-RECEIPT.md#review-captured-sparse-output-without-pandas) without installing pandas.

**Masked trace QA:** [Check exact zero-filled integer and complex traces](MASKED-TRACE-RECEIPT.md) independently of NumPy.

**Chart tick QA:** [Check numeric secondary-axis alignment](AXIS-ALIGNMENT-RECEIPT.md) from independently approved values and captured tick centers.

**Signal spectrum QA:** [Verify real-spectrum length, normalization, sample rate and exact payload](SPECTRUM-GRID-RECEIPT.md), including the ambiguous odd/even inverse grid.

## Try it in under a minute

Use a supported Node.js runtime with full ICU. Tested on Node 22.24.0
and 24.24.0 (both ICU 78.3). No npm install, browser or network needed
after cloning.

```sh
git clone https://github.com/aevumworks/digitwitness.git
cd digitwitness
node diagnose-cli.mjs examples/rounded-integer.json
```

Look for **`"first": "input_coercion"`**. The intended integer ends in 3,
but the JS Number passed to the formatter already ends in 2. Both the
display and accessible name agree on that wrong value. Check for early
conversion to Number **before** debugging the UI. Preserve the exact
decimal string or use BigInt for integer data when appropriate.

To investigate your own widget, copy [the sample](examples/rounded-integer.json)
and replace its fields with observations from the **same update**. Keep
the intended value in `input` as a string. Omit unknown observations rather
than inventing them. Run `node diagnose-cli.mjs my-capture.json` or pipe
one JSON observation to stdin. Avoid sharing reports containing private data.

| `first` | Next check |
| --- | --- |
| `input_coercion` | Compare the captured argument, including type, with the input. |
| `formatter_parts` | Compare the actual locale, options and parts with `expectedParts`. |
| `visible_text` | Inspect how the output tokens are joined or transformed. |
| `accessible_name` | Check the computed name for stale or different wording. |
| `insufficient_evidence` | Capture the field named in `missing`. |
| `none` | No observed difference in this sample; not proof of UI correctness. |

For `visible_text` and `accessible_name`, `textDifference` reports the
first differing logical position as a zero-based `codePointIndex` (not a
UTF-16 offset) with `expected` and `observed` Unicode labels. For example,
French grouping changed to an ordinary space is index 1,
`U+202F` → `U+0020`. A `null` label means that string ended. This is a
positional comparison, not a glyph position or an edit-distance alignment.

Exit 0 means the report was generated, **not** that all values agreed.
Invalid input returns 2. Intentional rounding that produces the same result
under the declared policy is not a visible error.

```sh
node --test
node probes.mjs
node intl-sweep.mjs
```

## Reproducible development cases

The dependency-free probes use explicit mutations at one stage each:
coercion to Number, splitting astral glyphs into UTF-16 units, passing
localized digits to an ASCII-only numeric parse, retaining a stale
accessible name, and recombining an integer part after it rounded across
a carry. Clean cases include bidi-aware Arabic output and non-BMP digits.
The probes compare against known labels; they do not estimate field
failure rates or accuse every component that uses these APIs.

Capture the argument's actual type plus its serialized value (use the
canonical `String(value)` for Number and explicitly record `-0`).
The expected decimal is ASCII text and is passed directly to
[`Intl.NumberFormat.formatToParts`](https://tc39.es/ecma402/#sec-tointlmathematicalvalue),
with the same locale and expression of formatting policy on both sides.
Use options that intentionally preserve your required digits; intentional
rounding is not failure. The reference fails closed on an engine that does
not demonstrate exact decimal-string support.

## When a digit is lost before the formatter: JSON numbers

A plain JSON numeric token may already be rounded when `JSON.parse` returns
a JavaScript Number. Modern engines expose the original primitive token in
the [reviver's source context](https://tc39.es/ecma262/2026/multipage/structured-data.html#sec-json.parse).
Try the formatter-only diagnostic on the raw JSON **before** parsing and
reserializing it:

```sh
node json-source-witness.mjs examples/raw-numbers.json count amount safe
```

On Node 24.24.0 the ordinary Number path changes 9007199254740993 to
9007199254740992 and 0.1234567890123456789 to 0.12345678901234568.
Both are diagnosed as `input_coercion`. The original token passed as a
string avoids the discrepancy under this declared formatting policy.
The control 42 has no observed formatter discrepancy in either path.
All successful formatter-only observations still return
`insufficient_evidence` for the visible layer: no display or accessibility
tree was observed.

For your own raw JSON object, select one or more top-level numeric
fields by name. The example accepts finite fixed-point tokens with at most
20 fractional digits; it rejects exponent notation, missing fields, nested
fields and unsupported runtimes. It uses explicit en-US formatting with
no grouping and up to 20 fractional digits, so trailing zeros may be
intentionally suppressed. This is not a replacement JSON parser, a
schema validator, or an automatic conversion of an application's numbers.
Like JSON.parse, it observes the last surviving member of a duplicate key;
it does not detect duplicate keys. Keep reports private if source values
are sensitive. Exit 0 means the report was generated, not that UI
correctness has been established.

## Scope

- Compare logical Unicode tokens exactly, including separators and bidi
  marks. This is not visual ordering, pixel comparison, clipping,
  animated digit wheels, or detection of internal segmentation that makes
  no difference to observed text. A policy which deliberately changes the
  accessible wording needs an appropriate external canonicalizer.
- Supply the name actually observed in the accessibility tree, not merely
  the value of an attribute ([AccName algorithm](https://www.w3.org/TR/accname-1.2/)).
  No claim about what a screen reader says. The included synthetic inputs
  label the accessible channel; they are not accessibility-tree observations.
- Input/coercion classification means the recorded argument would format
  differently under the declared policy, not proof of a particular code
  path or that a later layer could not have recovered the digits.
  `argumentTextValueChanged` compares recorded plain-decimal text after
  normalization, including the scientific notation used by canonical
  Number strings; it does not reconstruct an arbitrary IEEE-754 value.
  For example, a capture of `1e+21` agrees with
  `1000000000000000000000` but differs from
  `1000000000000000000001`. A difference can still be hidden by the
  declared display rounding policy. Fixed-point input syntax is unchanged.
- A formatting-token comparison may detect a parts mismatch even when the
  concatenated text agrees. Missing fields return insufficient evidence
  unless a prior stage already diverged. No API keys, external calls, or
  installation are needed for the core checker.

## What one runtime actually did

On Node 24.24.0 / ICU 78.3, [the pinned sweep](observed-icu.json)
exercised 78 resolved numbering systems. Across all 78, formatting the
string `9007199254740993` exactly matched BigInt and differed from
formatting the value after coercion to Number. For localized numerals,
77 systems failed the per-glyph ASCII parse baseline and 40 failed
UTF-16-unit decoding; the mapped code-point baseline passed this entire
probe. Han decimal glyphs are a concrete reason not to assume that
every localized digit has Unicode category Nd. These are probes, **not**
78 observed product failures or guaranteed results for another engine.

A separate Linux x64 compatibility run using the official
[Node 22.24.0 distribution](https://nodejs.org/en/blog/release/v22.24.0)
(checksum matched) passed all 45 tests, as did Node 24.24.0. The CLI sample
and JSON-source reports matched exactly; the live 78-system sweep matched
except for runtime metadata. Both runtime builds use the same ICU 78.3 /
CLDR 48.0, so this is not an ICU-version comparison or a guarantee for all
Node 22 versions or platforms.

## Pinned real formatter replay

At [a pinned react-number-flow-input revision](https://github.com/daformat/react-number-flow-input/blob/e9b83a4ed3efadd2d55291c0ca878e4381c2ccb5/src/utils/formatting.ts#L107-L124),
the `en-US` helper with **opt-in** `format: true` returned `1.9999` for
`0.9999` and `1,000.9995` for `999.9995`. The adjacent `999.9994`
control and all three default `format: false` runs preserved the input.
The independently recorded sanitized arguments were unchanged. The helper
formats with the default fractional policy and then rejoins the original
fraction, so a rounding carry crosses into the substituted integer.
This is a reproducible helper-level discrepancy; React rendering,
form state, callbacks, and browser accessibility were not tested.

```sh
git clone https://github.com/daformat/react-number-flow-input.git /tmp/number-flow-input
git -C /tmp/number-flow-input checkout --detach e9b83a4ed3efadd2d55291c0ca878e4381c2ccb5
node replay-input.mjs /tmp/number-flow-input | diff -u observed-formatter.json -
```

This optional harness imports only two hash-checked upstream TypeScript
files; no installed upstream dependencies, vendored source, or changed
upstream files. The recorded reports were generated on Node 24.24.0.

## Integer identity can collapse even when the row count is unchanged

The previous probe checks one value before formatting. A separate
data-delivery diagnostic checks the number of distinct integer
identifiers preserved when a JSON array is read using JavaScript Number.

```sh
node json-id-witness.mjs examples/sqlite-numeric-ids.json id
```

This source fixture was actually exported by SQLite 3.54.1 via Node
24.24.0's built-in `node:sqlite` module, using a fictional table with
five distinct signed 64-bit integer primary keys. It is not customer
data. SQLite's JSON numeric tokens preserve all five exact integers.
Ordinary JSON.parse still returns five rows, but a Map keyed by those
numeric IDs has only three keys. Two pairs of distinct IDs become
the same Number. Exporting `CAST(id AS TEXT)` instead preserves all
five keys in the explicit string-ID control.

The command reads the original numeric tokens via modern JSON.parse
reviver source context, compares their exact integer identity with the
actual Number keys, and reports counts plus zero-based collision row
indices. Original duplicate numeric IDs are counted separately. It
accepts one top-level array of records with a selected plain integer
numeric field; exponent notation, strings, noninteger and nonfinite
values are refused. Signed zero is the same mathematical integer as zero.
It does not detect duplicate JSON member names, inspect any external
database, change imported IDs or establish source provenance. It
returns 1 if distinct integer IDs collapse, 0 if not, and 2 if unable
to audit. The report exposes no raw IDs, but row indices and counts
may still be sensitive.

The real SQLite integration is in `json-id-witness.test.mjs`.
This is known JavaScript numeric behavior exhibited at a data handoff,
not a SQLite bug or a claim about arbitrary identifier formats.

### Exact identity even without collisions

Use `--require-exact-ids` to additionally require that each Number
represents the original mathematical integer exactly (not merely that
distinct keys stay distinct). In a separate synthetic SQLite table,
the three keys 42, 9007199254740993 and 9223372036854775807 produce
three distinct Number keys, but converting those Numbers back to exact
integers matches only one of the three source keys. The default
collision audit exits 0; the strict audit exits 1 and reports changed
zero-based row indices 1 and 2. Exact integers beyond the safe-integer
range, such as 9007199254740992, still pass when representable.
The flag checks integer value, not decimal spelling, and does not
verify a particular application join or recover a lost original token.

```sh
node json-id-witness.mjs examples/sqlite-numeric-ids.json id --require-exact-ids
```

## Nanosecond differences before formatting

[OTLP's JSON encoding](https://opentelemetry.io/docs/specs/otlp/#json-protobuf-encoding)
uses decimal strings for 64-bit numbers, including nanosecond
timestamps. Being able to represent one timestamp exactly in a double
does not prove its nearby values or their differences are exact.

The pinned official v1.3.2
[trace](https://github.com/open-telemetry/opentelemetry-proto/blob/v1.3.2/examples/trace.json),
[logs](https://github.com/open-telemetry/opentelemetry-proto/blob/v1.3.2/examples/logs.json)
and [metrics](https://github.com/open-telemetry/opentelemetry-proto/blob/v1.3.2/examples/metrics.json)
teaching examples contain nine timestamp occurrences. All nine
strings happen to round-trip mathematically through Number on Node
24.24.0; they are not safe-integer guarantees. To stress the conversion,
generate 513 **synthetic** consecutive integers centered on the actual
example's starting timestamp, from minus 256 ns to plus 256 ns.
They collapse to just three distinct Number values. All 512 adjacent
one-nanosecond intervals are changed; 510 become zero. This is a
counterfactual Number-coercion experiment, not a bug report against
OTLP or an observation of real telemetry loss.

Download the three original teaching JSON files and run the pinned
offline replay (it verifies their Git blob hashes):

```sh
node otlp-examples-replay.mjs trace.json logs.json metrics.json
```

For your own local measurements, provide a JSON array of canonical
uint64 decimal strings in the order you want to compare:

```sh
node timestamp-delta-witness.mjs timestamps.json
```

The tool compares exact BigInt differences with Number conversion
before subtraction, including cases where both endpoints are exact
but the difference is rounded. Exit 1 means either timestamps or
intervals changed under that conversion, 0 means no observed change,
and 2 means invalid data. It reports positions/counts, not the original
timestamps; repeated identical strings are not new collisions. This
does not parse arbitrary OTLP exports, determine event ordering,
measure clock precision, or certify a viewer's actual rendering.

## An apparently harmless jq arithmetic step can alter IDs before JavaScript

The same five-row SQLite export above is enough to exhibit a separate
handoff failure. An actual local jq executable (reported version 1.7;
build configuration includes a 1.7.1 source directory) was run with six
filters. Python's integer-preserving JSON decoder independently compared
each synthetic row label and mathematical integer with the original:

| Filter | Rows | Distinct integer values | Changed surviving IDs | Missing rows |
| --- | ---: | ---: | ---: | ---: |
| Identity | 5 | 5 | 0 | 0 |
| `map(.id |= tonumber)` | 5 | 5 | 0 | 0 |
| `map(.id |= .+0)` | 5 | 3 | 3 | 0 |
| `unique_by(.id)` | 5 | 5 | 0 | 0 |
| Add zero, then unique by ID | 3 | 3 | 1 | 2 |
| Convert to text, then unique by ID | 5 | 5 | 0 | 0 |

All six commands exited successfully. In particular, adding zero
retains the row count but changes three original integer values.
Deduplicating afterward silently drops two different original rows.
The source-preserving text control avoids both on this build.

    python jq-id-replay.py

This is documented [jq 1.7 number behavior](https://jqlang.org/manual/v1.7/),
not a new defect report. The replay uses already numeric JSON tokens,
not a test of converting arbitrary strings with `tonumber`. Build
options and versions can change preservation behavior. Prefer explicit
text identifiers at export and compare against independent source
identity before accepting any transformed or deduplicated result.
Converting to text after arithmetic cannot recover digits already lost.
No external dataset, network, real customer records or write to the
source fixture is involved.

## Compare IDs with an independent original export

The single-file Number diagnostic cannot establish what a prior tool
already changed. If a stable, unique string row key is available, use
the two-file exact integer receipt:

    node json-id-handoff.mjs original.json delivered.json label id

It accepts top-level arrays of records with distinct nonempty string
keys and plain integer IDs, as JSON number tokens or canonical integer
strings. It compares mathematical integer values (including signed
zero equivalence) without converting the original token to Number.
Numeric-to-text conversion and row reordering are allowed; changing
the association of an ID to its row, missing rows or new rows are not.
The reference must contain at least one row; each input is capped at
16 MiB and integer tokens at 256 characters. The two-file receipt now
rejects duplicate JSON member names in either input, including escaped
spellings of the same decoded name and nested objects. Unlike ordinary
JSON.parse, it does not silently accept a surviving last value. On Node
24.24.0, 392 synthetic nested-object cases agreed with an independent
Python object-pairs oracle (44 duplicate cases); all eight targeted tests,
including the actual jq replay, passed. This is not a general schema or
identity generator, and it cannot validate the source key's provenance.

The CLI reads both files as strict UTF-8 before comparing identities.
In a real local negative control, two otherwise identical JSON records
whose row keys contained different invalid UTF-8 bytes (FF versus FE)
were previously decoded to the same replacement character by Node's
ordinary text reader and falsely matched. The CLI now refuses malformed
UTF-8 with exit 2 instead; a legitimately encoded U+FFFD, Chinese text
and supplementary characters still work. The existing JSON parser's
leading-BOM policy remains unchanged. String API callers are responsible
for decoding their original bytes without information loss.

Exit 0 means matched, 1 means observed differences, and 2 means
unable to audit. The report includes zero-based positions, not raw
identifier values. Keep reports local if row positions are sensitive.
No source or output file is modified.

### Native SQLite and JavaScript can make opposite delivery decisions

Run the [offline replay](sqlite-json-duplicate-replay.mjs) with Node
24 or later providing the required SQLite module and JSON source context:

```sh
node sqlite-json-duplicate-replay.mjs
node --test sqlite-json-duplicate-replay.test.mjs
```

The independently approved row has ID 2. The same six synthetic JSON
arrays were parsed using Node 24.24.0 (SQLite 3.54.1) and independently
using Python 3.12.16 with SQLite 3.55.0. Native Python object parsing
and JavaScript agree on the last surviving member in these fixtures;
both SQLite versions project the first matching ID.

| Input case | SQLite ID | JavaScript ID | Strict handoff |
| --- | ---: | ---: | --- |
| Duplicate ID, 1 then 2 | 1 | 2 | Refused |
| Duplicate ID, 2 then 1 | 2 | 1 | Refused |
| Escaped name for first ID, 1 then 2 | 1 | 2 | Refused |
| Unique outer ID, nested duplicate | 2 | 2 | Refused |
| IDs in distinct object scopes | 2 | 2 | Matched |
| Identical duplicate ID, 2 then 2 | 2 | 2 | Refused |

All six report `json_valid=1` in both tested SQLite builds; `json()`
also returned exactly the same minified fixture bytes, preserving the
duplicates. Three cases produce opposite ID acceptance decisions.
Even checking the projected value and syntax together is therefore
insufficient on these inputs. Reject ambiguous members at the original
text boundary, before projection or normalization, not only after a
lossy object parse. The existing two-file receipt accepts the valid
separate-object control and refuses all five ambiguous arrays.

[SQLite documents](https://www.sqlite.org/json1.html#the_json_function)
that preserving duplicate labels through `json()` is not guaranteed.
This is an interoperability observation of specific native runtime
versions, not a claim that SQLite or JavaScript is defective or that
every future version chooses the same member. It tests synthetic
integer identity, not authentication or arbitrary SQL/JSON syntax.

### Optional member-name guard for SQLite JSON path consumers

Two distinct JSON members can still alias in a SQLite path lookup.
For example, the raw JSON names `"id\u0000legacy"` and `"id"` are distinct
after decoding; ordinary JavaScript and Python object parsing retrieves
the exact `id` member. The native SQLite versions above instead use the
prefix before U+0000 for this lookup, as described in
[SQLite's JSON quirks](https://www.sqlite.org/json1.html#quirks).

In a synthetic approved row with ID 2, the delivered row
`{"key":"a","id\u0000legacy":1,"id":2}` passes the default exact JSON ID
receipt, but actual SQLite `json_extract(...,'$[0].id')` returns 1.
Reversing the two member positions returns 2; with only the NUL-suffixed
name, SQLite returns 1 although neither JavaScript nor Python has an
exact `id` member. Both tested SQLite versions reported valid JSON.
This is an observed consumer difference, not a duplicate-name bug
in the exact-object receipt.

If your downstream consumer uses SQLite JSON paths and you want a
conservative rule that refuses this class of alias, opt in:

```sh
node json-id-handoff.mjs original.json delivered.json label id --reject-nul-member-names
```

Both original and delivered text are checked; any decoded member name
containing U+0000 (including nested ones) causes exit 2. An ordinary
string value containing U+0000 is unaffected by this rule, and the
default exact JSON identity behavior is unchanged. It does not
rewrite names, predict all path syntax, or guarantee SQL extraction
semantics for other cases. The executable regression checks the native
SQLite projection as well as the actual CLI exit/status behavior.

### Duplicate-name check cost (single-machine replay)

Fresh checkout `2f3a499`: Node 24.24.0 ran all 58 tests locally,
with no skips. For an additional offline measurement, synthetic records
had a distinct string row key, an exact integer above 2^53, and a
nested object containing two text fields. The delivery reversed the
record order. The old and new checkers agreed exactly on every report.
After one warmup per checker, seven timed runs per checker alternated
order; below are the medians on this particular Linux cloud worker.

| Rows per input | UTF-8 bytes per input | Old median (ms) | Duplicate-aware median (ms) |
| --- | ---: | ---: | ---: |
| 1,000 | 82,891 | 22.71 | 25.97 |
| 10,000 | 838,891 | 285.72 | 375.68 |
| 50,000 | 4,238,891 | 1698.20 | 2121.71 |

The observed additional time was about 14–31% for these valid synthetic
arrays; this is not a general throughput or memory guarantee. The
old source was blob `01814e328c95497f85f4be94882445e78a3c5f3f`.
Both inputs were checked on every timed run; no file I/O was timed.

The actual jq replay above is now an optional integration test:
unchanged and text-first results match the original on the observed
build; adding zero rejects three changed IDs even with five rows
present, and subsequent deduplication rejects the missing rows.
A same-count swapped-ID control also fails despite an identical
integer multiset. This check is orthogonal to the single-file audit
and is not a proof that any system's identifier is semantically correct.

## A single blank CSV identifier can corrupt other rows

A CSV import can lose integer identity before a JavaScript formatter
or JSON handoff even sees the data. In a fixed synthetic example, three
IDs around 2^53 are distinct and exactly represented without missing
values. Appending one row with a blank ID changes default pandas type
inference. The [pandas 2.2 nullable integer documentation](https://pandas.pydata.org/pandas-docs/version/2.2/user_guide/integer_na.html)
explains this floating-point promotion.

Run the optional local experiment (actual pandas 2.2.3):

    python pandas-nullable-id-replay.py

An independent Python CSV/Decimal decoder compares the original
row labels and mathematical integers to the exported CSV. It does
not use pandas to determine the expected result.

| Import policy | Rows | ID dtype | Distinct nonblank IDs | Changed nonblank IDs |
| --- | ---: | --- | ---: | ---: |
| Default, no blank row | 3 | int64 | 3 | 0 |
| Default, one blank row | 4 | float64 | 2 | 2 |
| Default, then cast to nullable integer | 4 | Int64 | 2 | 2 |
| Explicit nullable integer at import | 4 | Int64 | 3 | 0 |
| Explicit text at import | 4 | string | 3 | 0 |
| Nullable backend at import | 4 | Int64 | 3 | 0 |

The late cast produces a plausible integer column but cannot recover
the two changed values. All five nullable cases retain four row labels
and one blank. Explicit text is preferable for opaque identifiers,
especially where leading zeros matter; these particular fixtures
test mathematical integer identity only, not text fidelity, arbitrary
CSV dialects, or all missing-value conventions. All computations are
local, with no customer records or external service. The observed
result is not a new pandas bug claim.

The optional Node integration test executes the real replay when
Python and one of the explicitly observed pandas versions below are
available. Other versions can be investigated with the standalone
script; the regression does not assert version-invariant behavior.

## Individually exact partitions can lose IDs when concatenated

The missing-value experiment above is not the only way a data pipeline
promotes an integer column. In actual pandas 2.2.3, two explicitly typed
partitions (`int64` and `uint64`) containing four distinct integers
around 2^53 and 2^63 were each checked against independent Python
integers before concatenation. No missing values are present.

```sh
python pandas-signed-unsigned-replay.py
```

| Concatenation policy | Output ID dtype | Distinct IDs | IDs changed before and after CSV export |
| --- | --- | ---: | ---: |
| Native mixed signed/unsigned | float64 | 3 | 3 |
| Nullable mixed signed/unsigned | Float64 | 3 | 3 |
| Convert to text after concatenation | string | 3 | 3 |
| Convert each exact source to text first | string | 4 | 0 |
| Both uint64, verified nonnegative inputs | uint64 | 4 | 0 |
| Force uint64 with a negative input | uint64 | 4 | 1 |
| Text first with a negative input | string | 4 | 0 |

Every case keeps four stable row labels. The reference comparison uses
Python integers before export and an independent CSV/Decimal consumer
after export. Nullable integer dtypes alone do not prevent mixed-sign
promotion, and blindly casting to unsigned can change a valid negative
identifier even while the distinct count remains four. Prefer an
explicit text schema for opaque IDs. These are fixed synthetic controls,
not a pandas defect claim, a general integer cast recommendation, or
an audit of arbitrary CSV. See [NumPy promotion rules](https://numpy.org/doc/stable/reference/arrays.promotion.html)
for the common dtype issue. The existing optional pandas regression
test executes both experiments with the observed versions below.

### Cross-version actual wheel replay

Both pandas studies were repeated in isolated temporary package targets
on Python 3.12.16 with the same NumPy 2.3.5 runtime. We compared every
reported field of all six nullable-column and seven signed/unsigned
partition cases, not just the final pass count. The complete case
reports agree across pandas 2.2.3, 3.0.0 and 3.1.2.

| Observed pandas version | Cases matching the 2.2.3 baseline | Full local tests |
| --- | ---: | ---: |
| 2.2.3 | 13/13 | 60 passed, zero skipped |
| 3.0.0 | 13/13 | 60 passed, zero skipped |
| 3.1.2 | 13/13 | 60 passed, zero skipped |

The newer versions were installed from downloaded CPython 3.12 Linux
x86-64 wheels in separate temporary directories. Recorded SHA-256 for
the local downloaded wheel files (not independent signature claims):

- 3.0.0: `69780c98f286076dcafca38d8b8eee1676adf220199c0a39f0ecbf976b68151a`
- 3.1.2: `fd9db4e343bdea7949c1daa8c532839ebf3ab00176b435b51cd8528af1e3d045`

These are three specific releases and one common dependency environment.
The two optional tests accept exactly these observed versions; a newer
library or different dtype backend is not presumed equivalent. No
runtime dependency or package files were added to DigitWitness.

## SQLite JSON extraction can lose integer identity before JavaScript reads it

A second native SQLite route is different from the signed INTEGER export
above: store authored JSON documents with plain integer tokens, including
values outside the SQL signed 64-bit INTEGER range. In SQLite 3.54.1
(Node 24.24.0), `json_type(doc,'$.id')` reports `integer` for all nine
source values, but `typeof(json_extract(doc,'$.id'))` reports `real`
for four of them. The SQL scalar projection and `->>` agree. Using
`setReadBigInts(true)` keeps in-range SQL integers exact in the driver;
it cannot repair a value already rounded to REAL by SQL.

| Projection on the same 9 rows | Distinct IDs | Changed mathematical integers |
| --- | ---: | ---: |
| JSON integer text (`doc -> '$.id'`) | 9 | 0 |
| SQL scalar (`json_extract` or `->>`) | 7 | 3 |

The actual SQL `COUNT(DISTINCT ...)` already finds only seven scalar
identities **inside SQLite**, not merely after a JavaScript Map. The
collisions are 2^63 versus 2^63+1 and -2^63 versus -2^63-1.
Exactly 2^63 is representable as REAL; its successor is not. The
third changed value (2^64-1) does not collide in this fixture.
A separate native Python SQLite 3.55.0 check reproduced counts 9/7/9
and the same two collapsed groups. This is documented storage-class
behavior, not a SQLite bug.

```sh
node sqlite-json-scalar-replay.mjs
node --test sqlite-json-scalar-replay.test.mjs
```

Where the independently approved contract is a plain decimal integer
identifier, check the original token and parse with an exact integer
type or retain validated text before grouping. `->` returns JSON text,
not an assurance about arbitrary JSON lexical representations, duplicate
members or other identifier formats. Do not silently cast an already
rounded REAL back to INTEGER and call it recovered. This local demo
contains only fictional records; it does not access an external database.

### Check your own approved integer list against the native SQLite projection

```sh
node sqlite-json-id-audit.mjs approved-ids.txt
```

Create the independent local input before any numeric conversion: one
canonical decimal integer per line, no header/blank row, leading zero,
negative zero, exponent or fraction. LF and CRLF work. Up to 10,000 IDs,
40 digits each, 500,000 input bytes. A local in-memory SQLite database
constructs one simple JSON object per ID and compares exact integer
identity, SQL scalar grouping and source duplicates. The report includes
only statistics and zero-based row indices, not raw IDs; the source file
remains unchanged. Exit 0 means all mathematical IDs remained exact, 1
indicates changes or new collisions, 2 an invalid/unavailable audit.
An exactly representable REAL may pass identity but is reported as REAL.
This is not a verifier of an arbitrary existing table, SQL affinity,
JSON object syntax, key provenance or external database.

Actual 10,000 distinct consecutive integers around the signed-64-bit
boundary give 5,003 SQL scalar identities and 4,997 changed IDs. An
independent exact-integer/binary64 calculation agrees with both counts
and all changed row indices. Existing duplicates are reported separately
and do not count as newly collapsed IDs. This is a synthetic stress
fixture, not a real database error-rate or performance claim.

## SQLite-to-pandas: an explicit final Int64 dtype may still lose an identifier

In [the native replay](pandas-sql-id-replay.py), a four-row in-memory
SQLite INTEGER table stores three distinct nonmissing values near
2^53 and one SQL NULL. A direct sqlite3 query independently verifies
all exact integers before pandas reads them. Actual pandas 2.2.3 and
3.1.2 (SQLite 3.55.0) show the same value results:

| Materialization path | Wrong ID in memory and exported CSV |
| --- | --- |
| Ordinary full SQL read | b |
| Ordinary two-row chunks, then concat | b |
| Explicit `dtype={"id":"Int64"}`, full read | b |
| `coerce_float=False`, alone or with explicit Int64 full read | b |
| Explicit `dtype={"id":"string"}`, full read | b |
| Explicit Int64, two-row chunks, then concat | none in this layout |
| `dtype_backend="numpy_nullable"`, full or two-row chunks, including explicit Int64 with backend | none |
| SQL `CAST(id AS TEXT)` before materialization | none |
| `dtype_backend="pyarrow"` (optional) | none |

The two ordinary chunks are individually numerically exact; concatenation
promotes them to float64 and rounds the large odd integer. More
surprisingly, the full explicit nullable-int read displays `Int64`
but has already rounded the identifier. For this fixture both nullable
backend paths preserve the original numeric values, and SQL text
projection avoids numeric inference of the identifier. This is a
controlled result for the stated versions and layouts, not a guarantee
for arbitrary databases, types or queries. Never rely on chunk size, disabling float coercion, or an apparent
final string/integer dtype as a precision contract; compare against an independent source key/ID
record. The replay checks numerical integer identity, not lexical
formatting such as leading zeros.

```sh
python pandas-sql-id-replay.py
node --test pandas-sql-id-replay.test.mjs
```

See the [official SQL reader options](https://pandas.pydata.org/docs/reference/api/pandas.read_sql_query.html) for backend and dtype configuration.
The earlier [pandas discussion #13049](https://github.com/pandas-dev/pandas/issues/13049)
reports chunk-dependent inference and has a comment suggesting the
explicit Int64 workaround. The full-read counterexample here is a
separate, version-pinned observation about that suggestion; it does not
assert the entire long-running issue is unresolved.
The native replay needs pandas; pyarrow is optional. No database
connection beyond a disposable local in-memory SQLite table, no
external data, and no claim of a new pandas defect.

## SQLite column affinity can collapse literal identifiers before export

A string-bound identifier is not necessarily stored as text. For example,
the strings `000123`, `123`, `+00123` and ` 123 ` can become the same
integer in an ordinary numeric-affinity column. A high-precision value
can also lose its distinction before any JavaScript or CSV conversion.

```sh
node sqlite-text-affinity-audit.mjs --demo
node sqlite-text-affinity-audit.mjs approved-id-strings.json NUMERIC
node --test sqlite-text-affinity-audit.test.mjs
```

Use a small JSON array of independently approved **strings**, with no
header or numeric JSON values. Select one of TEXT, NUMERIC, INTEGER,
REAL, ANY (ordinary table), or STRICT_ANY (strict table). The audit
inserts the strings through bound parameters into disposable SQLite,
reports storage type changes, changed textual spellings, SQL distinct
count and new collision row indices. Exit 0 requires exact text for
every row; 1 means the tested affinity does not preserve it; 2 means
invalid or unavailable evidence. Source duplicate strings are not new
collisions. Output contains row indices, not the original ID contents.
The input is limited to 10,000 strings, 256 UTF-16 units each, and
500,000 UTF-8 bytes; NUL and unpaired surrogates are rejected.

Actual Node 24.24.0 (SQLite 3.54.1) and independent CPython 3.12.16
(SQLite 3.55.0) replayed the same twelve distinct text IDs, including
leading zeros, exponent notation, surrounding spaces, large integer
spellings, and a full-width numeric string:

| Declared column | Exact text rows | SQL distinct values |
| --- | ---: | ---: |
| TEXT | 12/12 | 12/12 |
| NUMERIC / INTEGER / REAL / ordinary ANY | 3/12 | 7/12 |
| ANY in STRICT table | 12/12 | 12/12 |

All twelve rows remain present in every case. SQLite also collapses
`9223372036854775808` and `9223372036854775809` into the same REAL
under numeric affinity. These are expected SQLite affinity semantics,
not a database defect. See [SQLite type affinity](https://sqlite.org/datatype3.html)
and [the STRICT table ANY type](https://sqlite.org/stricttables.html).

This is a disposable bound-string simulation, not a reader or migration
of an existing database; it does not model arbitrary SQL expressions,
collations, constraints, adapters, or transformations after insertion.
If identifiers are lexical, prefer an explicitly text-preserving
data contract and verify the actual downstream consumer as well.

- [Exact integer SUM order audit](SQLITE-INTEGER-SUM-REPLAY.md): native SQLite overflow can depend on order even when the final integer total fits.

## Exact TEXT storage does not establish exact identifier equality in a join

A database can preserve every input identifier byte-for-byte yet apply
a different equality relation in `DISTINCT`, grouping or joining.
The new bounded [SQLite collation audit](sqlite-collation-audit.mjs)
checks the effect of one explicitly selected built-in policy on a list
of independently distinct literal identifier strings using disposable
in-memory SQLite tables.

```sh
node sqlite-collation-audit.mjs --demo
node sqlite-collation-audit.mjs approved-identifiers.json NOCASE
node --test sqlite-collation-audit.test.mjs
```

Actual Node 24.24.0 / SQLite 3.54.1 and independent Python 3.12.16 /
SQLite 3.55.0 agreed on 16 invented strings, including four ASCII
case variants, three trailing-space variants, Unicode case variants,
composed/decomposed letters, fullwidth digits, and a trailing tab:

| Collation | Exact stored text | DISTINCT IDs | Same-roster join rows | Cross-identity matches |
| --- | ---: | ---: | ---: | ---: |
| BINARY | 16 | 16 | 16 | 0 |
| NOCASE | 16 | 13 | 28 | 12 |
| RTRIM | 16 | 14 | 22 | 6 |

No text was rewritten. With the explicit built-in NOCASE policy, the
four ASCII case variants form one group; the non-ASCII case variants
in this fixture remain distinct. RTRIM groups the three differently
space-suffixed strings, not the tab control. A native SQL equality
operation therefore expands the join even though storage is intact.
The offline test independently checks 511 nonempty subsets of nine
literal controls against an ASCII-only case or trailing-space oracle
for each of the three policies (1,533 comparisons).

Supply a JSON array of 1–1,000 distinct nonempty literal strings.
Exit 0 means the chosen policy preserved one-to-one literal equality
on the supplied roster, 1 means it created aliases, and 2 means review
unavailable. Output lists counts and zero-based collision indices,
not literal identifiers. The audit neither opens the user's database
nor changes collation or schema. It does not infer SQL collation
precedence, examine an actual query plan, handle custom collations,
NUL-containing or malformed strings, or declare that BINARY is
appropriate for every business rule. The three policies are compared
only against the explicitly declared literal-identity contract.

## Exact decimal fields through a real JSON batch

A structurally valid JSON export can still change numeric values. This
source-only receipt compares independently approved numeric fields **by a
stable string record key**, using Python's exact `Decimal` parser for raw
JSON tokens instead of binary floating point. It compares mathematical
values, not spellings (`1.0` and `1e0`, or signed and unsigned zero, agree).
A numeric string or null does not satisfy a required numeric field.

```sh
python3 json_decimal_receipt.py approved.json delivered.json --key key --field value
```

Exit 0 matches the selected numbers and membership; 1 reports changed,
missing or nonnumeric fields, missing or added record indices; 2 means the
review is unavailable. Duplicate object names and row keys are rejected.
The trusted small-input contract limits each file to 4 MiB, 10,000 rows,
32 selected fields, 256 characters per number token and an absolute Decimal
tuple exponent of 10,000. Reports contain field names and row indices, not
record keys or numeric contents. It does not compare unrelated members,
record order, numeric spelling or approve a business decision; by default
signed-zero representation is ignored. It does not modify either file.

### Optional signed-zero direction contract

For scientific/directional numeric data, the sign of exact zero can
matter even when the mathematical value is equal. Enable the explicit
opt-in (the ordinary default is unchanged):

```sh
python3 json_decimal_receipt.py approved.json delivered.json --key key --field value --preserve-signed-zero
python3 json_signed_zero_replay.py
```

The receipt uses the sign retained by the source JSON number token's
Decimal value. It records `preserve_signed_zero: true` and reports
`different_zero_sign` only when two exact zeros differ in sign.
A nonzero that underflows to zero is still `different_value`, not a
zero-sign event. Equivalent negative zero spellings compare equal.

An original eight-record fixture was parsed and serialized with actual
CPython 3.12.16 and Node 24.24.0. The source negative zero spellings
are -0, -0.0 and -0e5, plus three positive zeros, a nonzero near zero
and an ordinary finite control. A native direction probe uses the sign
of each runtime's atan2(value, -1) result. For zero this distinguishes
the two sides of the branch cut; it is not a geospatial inference.

| Native JSON round-trip | Negative-zero tokens retained | Changed exact values (ordinary) | Additional zero-sign changes |
| --- | ---: | ---: | ---: |
| CPython | 2 of 3 | 1 (underflow) | 1 |
| Node | 0 of 3 | 1 (underflow) | 3 |

Node parsed all three negative zeros with negative direction, then
serialized all as positive zero, reversing that direction. CPython
already parsed the integer spelling -0 as int zero; the two float
spellings retained negative direction. The exact source-token contract
locates all losses without reporting numeric contents or keys.
Only use the optional sign constraint when the intended numerical
contract calls for it; it is not full IEEE-754 bit equivalence or
a promise about every JSON consumer.

### Independently reproducible BatchReceipt integration

Use the [BatchReceipt source at 7381c53](https://github.com/aevumworks/batchreceipt/tree/7381c5303cd11bb5c9183e1a758b10ba8d92ea0b)
and the local Node runtime, then run:

```sh
python3 json_decimal_batch_replay.py /path/to/batchreceipt.py
```

The invented six-record source goes through two actual output paths: a
verbatim copy and Node `JSON.parse` followed by `JSON.stringify`.
Observed on Node 24.24.0 and CPython 3.12.16:

| Producer | Rows | BatchReceipt structural acceptance | Exact decimal check |
| --- | ---: | --- | --- |
| Verbatim | 6 | Pass | Pass |
| Node round trip | 6 | Pass | Four changed fields |

The latter rounds a large integer and a high-precision fraction, converts
`1e-400` to zero, and serializes the nonfinite result of parsing `1e400`
as null. Two controls, `1.25` and `42.00`, retain their exact mathematical
values. The real producer and BatchReceipt each exited 0 with exact stage
inventory. Both tools correctly answer their different questions; this
is native Number behavior, not a BatchReceipt or Node bug. The original
source bytes are unchanged. No external data, service or model is used.
Run the standalone contract and Node regressions with
`python3 -m unittest test_json_decimal_receipt -v`.

## An INTEGER update may succeed without applying the exact increment

A declaration of INTEGER (or even a successful STRICT INTEGER update) is
not sufficient evidence of exact integer arithmetic. In a synthetic
two-build replay, a signed 64-bit counter at its lower boundary was
decremented and native SQL arithmetic was compared to an independent
unbounded integer calculation.

```sh
python -B sqlite-integer-transition-replay.py
node --test sqlite-integer-transition-audit.test.mjs
python -B -m unittest test_sqlite_integer_transition_replay -v
```

Observed with Node 24.24.0 / SQLite 3.54.1 and Python 3.12.16 /
SQLite 3.55.0. Every case uses a fresh in-memory database, a parameterized
`UPDATE t SET v=v+?`, and an exact reference sequence.
The initial value is signed integer MAX or MIN; the four deltas move
twice beyond the bound and then mathematically return to the initial value.

| Native build and initial boundary | Ordinary INTEGER first overflow | STRICT INTEGER first overflow |
| --- | --- | --- |
| 3.54.1, maximum + 1 | accepted; REAL | rejected; original integer retained |
| 3.55.0, maximum + 1 | accepted; REAL | rejected; original integer retained |
| 3.54.1, minimum − 1 | accepted; REAL rounded to MIN | rejected; original integer retained |
| 3.55.0, minimum − 1 | accepted; INTEGER equal to old MIN | accepted; INTEGER equal to old MIN |

The last control is especially important: the tested 3.55.0 STRICT
operation reports one changed row although the exact decrement was
lost. Continuing with the four-delta sequence underflows twice, then
increments twice, leaving MIN+2 rather than the intended MIN. In the
upper-bound ordinary table, later ±1 updates leave the same REAL
number. Both builds preserve an in-range control above the JavaScript
safe-integer range when using actual signed integer bindings/readout.
These are measured native version-specific observations, not an
assertion about every SQLite release or a claim of a known upstream defect.

For an explicit proposed transition plan, store the starting value and
ordered deltas as canonical decimal signed-64-bit strings:

```json
["-9223372036854775808", "-1", "-1", "1", "1"]
```

```sh
node sqlite-integer-transition-audit.mjs plan.json
```

The audit uses independent BigInt prefix arithmetic; it reports the first
outside-range step, actual storage class, actual integer represented by
each value (including exact conversion of a finite integral REAL),
rejected steps, and whether the entire sequence remained exact.
Exit 0 means all steps are in range and exact in both isolated
native tables; 1 means not; 2 means input or comparison unavailable.
Up to 1,000 deltas, no existing database is opened or modified.
Do not treat a successful SQL statement, INTEGER storage class,
or later return to range as proof of exact progress. Check every
intermediate exact intended transition and transaction/concurrent-state
preconditions before applying it to real data.
[Frozen two-build output](sqlite-integer-transition-observed.json).

### Prevent the overflow before the update: a guarded statement

The [single-row guarded counter statement](sqlite-guarded-counter.sql)
is an executable reference for the narrow trigger-free fixture above.
It binds an exact signed INTEGER delta and qualifies the **current**
stored integer. For a positive delta, compare against MAX minus delta;
for a negative delta, compare against MIN minus delta. Both corresponding
bound subtractions are inside signed 64-bit range by construction.
The addition is only eligible when the range comparison passes.
Zero is a valid delta. A missing row, non-INTEGER value or non-INTEGER
binding deliberately produces no returned row. No independent pre-read
is used to decide whether the statement may update.

```sh
node sqlite-guarded-counter-replay.mjs
python -B sqlite-guarded-counter-replay.py
node --test sqlite-guarded-counter-replay.test.mjs
python -B -m unittest test_sqlite_guarded_counter_replay -v
```

Actual SQLite 3.54.1 (Node) and 3.55.0 (Python), each with 9 starting
integers × 9 delta integers × 2 storage modes (ordinary and STRICT):

| Native build | Exact accepted transitions | Rejected overflow transitions | Other refused controls |
| --- | ---: | ---: | ---: |
| SQLite 3.54.1 | 122 | 40 | 11 |
| SQLite 3.55.0 | 122 | 40 | 11 |

Independent unbounded integer arithmetic verifies each allowed post-state,
while every out-of-range guard leaves the original integer unchanged.
The controls include integral REAL bindings, nonintegral REAL, text,
NULL, missing rows and a preexisting REAL value in the ordinary table.

The Python replay additionally uses two actual connections to one
temporary database. For both upper and lower boundaries, in each table
mode, connection A holds a write transaction and makes the last safe
increment. Connection B's overlapping statement reports SQLITE_BUSY.
After A commits, B runs the same single guarded statement again and
receives zero rows; the committed boundary value remains exact. All four
controlled cases pass. This is a statement-level arithmetic pattern,
not generic retry advice, idempotency, a migration or proof of committed
state in the presence of triggers, additional writes, failed transactions,
or different schemas. Adapt the row identity to the actual application;
check the returned row count and the surrounding transaction result.
Do not run the fixture as a migration against a production database.
[Frozen observed matrix and two-connection controls](sqlite-guarded-counter-observed.json).

## SQLite numeric categories can collapse before export

In data and model-score delivery, an intentionally absent measurement
is not necessarily interchangeable with a NaN. Actual CPython 3.12.16
and SQLite 3.55.0 bound seven fictional values into a STRICT REAL
table. The database retained all seven row IDs.

| Intended value | SQLite type / read-back category | Actual JSON export |
| --- | --- | --- |
| NaN | null / null | null |
| Explicit NULL | null / null | null |
| Positive infinity | real / positive infinity | 9.0e+999 |
| Negative infinity | real / negative infinity | -9.0e+999 |
| 3.25 | real / finite | 3.25 |
| -0.0 | real / negative zero | 0.0 |
| +0.0 | real / positive zero | 0.0 |

The JSON number tokens shown are the actual observed SQLite export,
not a promise that consumers preserve their meaning. Even without a
JSON export, the stored NaN and explicit NULL are indistinguishable
in this fixture. For the two opposing infinities, row count and
nonnull count were both 2, yet SUM, TOTAL and AVG returned NULL.
An explicit SQL CHECK accepting NULL or values within ±1e308 rejected
both infinities; the NaN binding still arrived as an allowed NULL.
Validate intended numeric categories before binding, not only through
row counts or a range-or-null SQL check.

### Independent storage-class receipt

```sh
python -B sqlite_float_class_receipt.py received.sqlite expected-classes.json --table measurements --key id --column value
```

The independently supplied JSON plan maps each exact text ID to
an intended category, for example

```json
{"001":"finite_real","002":"nan","003":"null"}
```

Recognized categories: `null`, `nan`, `positive_infinity`,
`negative_infinity`, `positive_zero_real`, `negative_zero_real`,
`finite_real` (nonzero), `integer`. Text and blob storage are reported
as different, not automatically coerced. Exit 0 means exact
ID/category membership matched; 1 identifies changed/missing/extra
IDs; 2 refuses an unavailable, ambiguous or unsupported review.
This is a standard-library read-only SQL transaction over a small
trusted settled database, explicit ordinary main table and text-key
column (64 MiB DB, 10,000 rows, 2 MiB plan). It compares categories,
not finite magnitudes, NaN payload bits, source authenticity or
aggregate accuracy; it cannot recover a previously lost NaN.
SQLite may consult WAL/auxiliary files if present. Reports contain
row IDs, so keep them private. No source database changes are made.

```sh
python -B sqlite_float_class_replay.py
python -S -B -m unittest test_sqlite_float_class_receipt -v
```

[Actual observed native replay](sqlite-float-class-observed.json).
Two runs with the same SQLite toolchain produced identical JSON.
The [first targeted Linux/Windows workflow run](https://github.com/aevumworks/digitwitness/actions/runs/52015285343)
executed both actual tests without skips: native SQLite 3.46.1 and
3.49.1 respectively. The local recorded JSON uses 3.55.0. Runtime
JSON serialization and signed-zero behavior can vary by SQLite build.

## Run offline checks without installing packages

With Python 3.12 and Node.js 24 on PATH, from this repository:

```sh
python -S -B -m unittest discover -v
node verify-offline.mjs
```

Set `DIGITWITNESS_PYTHON` to the desired Python executable when it
is not named `python3`; the Linux/Windows workflow uses `python`.
The Node verifier invokes all shipped test files, selects the same
explicit Python executable for its independent JSON oracle, and
disables Python site packages. Only the three named optional pandas
tests and the optional jq integration may skip. Unexpected skips
fail the gate, even if the underlying Node test runner exits zero.

Actual local offline run: Python 11/11, Node 79/82 (three explicitly
optional pandas skipped; jq present). A negative control pointing
the Python oracle to an unavailable executable made the ordinary
Node runner succeed with four skips, but the gate rejected the
additional required oracle skip (exit 1). The expanded workflow
runs both suites as well as the two focused native SQLite tests.
Optional pandas/other integration research remains separately
reproducible; the offline gate does not pretend those skipped tests
ran.

## YAML mapping keys can disappear in a successful configuration parse

The [YAML 1.2 changes](https://yaml.org/spec/1.2.2/ext/changes/) describe
different boolean/integer resolution from YAML 1.1. This **optional,
parser-specific** receipt measures what the installed
[PyYAML SafeLoader](https://pyyaml.org/wiki/PyYAMLDocumentation.html)
actually constructs. It reports line/column, resolved tag and Python
type for collisions, without echoing key names or values:

```sh
python -m pip install PyYAML==6.0.3
python -B yaml_key_receipt.py config.yaml --string-keys
```

Exit 0 means no scalar-key collision in the supported scope (and no
nonstring keys when explicitly requested); 1 means a collision or key
type violation; 2 means unavailable. The regular gate permits a
nonstring key when it does not collide; `--string-keys` is intended for
configuration protocols requiring strings. The tool reports source pair
count, native local map sizes, and entries reachable from the constructed
root separately, since a duplicate parent can discard a whole map.
Only one trusted local UTF-8 document ≤1 MiB, standard scalar keys,
mapping/sequence collections, and depth ≤32 are supported. Anchors,
aliases, merge keys, nonfinite mapping keys, and custom tags are refused;
this is not a YAML conformance checker or a parser migration.

Run the [native regression](yaml_key_receipt_native.py):

```sh
python -B yaml_key_receipt_native.py
```

The [measured eight-case matrix](observed-yaml-key-receipt.json) on
PyYAML 6.0.3 contrasts SafeLoader with BaseLoader (that loader is an
all-string-oriented control, **not** a YAML 1.2 recommendation).
Four plain keys `yes`, `on`, `true`, `1` collapse into one Python
mapping entry; three keys `01`, `1`, `1.0` also collapse into one.
A quoted-string control retains all three keys. An overwritten nested
mapping retains only two reachable entries out of six declared source
pairs, though four native local entries exist across source maps.
The controlled tests never need a real configuration secret.

In the exact prior [public DigitWitness CI configuration](https://github.com/aevumworks/digitwitness/blob/b02158ce0f0043e749717efbcc82f08446cf6749/.github/workflows/native-storage.yml)
the actual PyYAML string-key gate flags line 2, column 1 (`on`):
34 source entries, 34 native reachable entries, no collision, one
nonstring key. This does **not** mean GitHub Actions parses that file
incorrectly; it illustrates why using a different library as an
independent configuration reader can alter the keys before any
downstream check executes.

### YAML 1.2 parser success isn't enough for JavaScript object projection

The installed [yaml 2.8.2 package](https://www.npmjs.com/package/yaml/v/2.8.2)
provides separate native Map and plain-object projections. The optional
receipt checks actual counts in both, with a controlled scalar-key scope:

```sh
npm pack yaml@2.8.2 --ignore-scripts
tar -xzf yaml-2.8.2.tgz
node yaml_js_projection_receipt.mjs package config.yaml
node yaml_js_projection_receipt.mjs package config.yaml --bigint
```

The exact package tarball SHA-256 used here and checked in CI is
`bf99551503fa80b353bab949227e18bd05f28b4f3117b593614f478e37c443b2`.
Use a clean scratch folder for extraction; the parser is an optional
dependency, not bundled by DigitWitness.

[Ten actual Node observations](observed-yaml-js-projection.json) show
that the same YAML 1.2 document can retain both typed keys in a native
Map but collapse into one plain-object property:

| Input keys | Map entries | Plain object entries |
| --- | ---: | ---: |
| yes, on, true, 1 | 4 | 4 |
| true, "true" | 2 | 1 |
| 1, "1" | 2 | 1 |
| null, "" | 2 | 1 |
| true: nested two-key map, "true": nested one-key map | 5 including nested | 2 including nested |

The same prior pinned DigitWitness workflow from the Python study has
34 source, 34 Map and 34 plain-object entries under this YAML 1.2 parser.
That doesn't guarantee Map-to-object conversion is lossless for other
inputs. Two adjacent 16-digit integer keys are refused as a parser
duplicate in the default number mode, but retain distinct entries under
`--bigint`. A single unsafe-integer Number key is marked conservatively
even if entry counts match.

The report includes positions/types, not key names or values. Exit 0
means the tested projection retains the supported key count and no
unsafe-integer Number key was detected; 1 means a detected collapse or
unsafe integer range; 2 means the review is unavailable. It requires one
UTF-8 YAML 1.2 document ≤1 MiB with standard implicit scalar keys and
bounded nesting. It refuses directives selecting another version,
parse errors/warnings, aliases, anchors, merge/explicit/custom tags,
complex and nonfinite keys. It is not a general YAML or numeric fidelity
validator, and it does not claim that every application uses an object
projection. Reproduce independently: `node yaml_js_projection_native.mjs package`.

### Equal-count joins can silently change which records were paired

SQLite's [collation precedence](https://sqlite.org/datatype3.html#collating_sequences)
can make the orientation of an equality expression or a USING clause
matter when its two columns have different collations. In a closed
fixture, the left column uses NOCASE and the right column uses RTRIM.
Both tables contain three distinct, exact literal row IDs and code
values. With the independently approved NOCASE pairing, matching `A`
to `a` and `C` to `C` is correct. Reversing the comparison instead
matches `B ` to `B` and `C` to `C`. The same row count (two), distinct
pair count (two) and input rows therefore hide a lost and an unexpected
relationship.

| Native SQLite query | Result rows | Approved pair receipt |
| --- | ---: | --- |
| l JOIN r ON l.code = r.code | 2 | match |
| l JOIN r ON r.code = l.code | 2 | reject |
| l JOIN r USING(code) | 2 | match |
| r JOIN l USING(code) | 2 | reject |
| Explicit NOCASE | 2 | match |
| Explicit RTRIM | 2 | reject |
| Explicit BINARY | 1 | reject |

The [Node native fixture](sqlite-join-pair-receipt.mjs) and independent
[Python native replay](sqlite-join-pair-replay.py) use actual SQLite
without network or external data. All seven query outputs agree.
This is expected collation semantics, not an SQLite defect or a general
prescription to use NOCASE. The supplied case explicitly approves that
relationship policy.

```sh
node sqlite-join-pair-receipt.mjs --demo
python -S -B sqlite-join-pair-replay.py
node --test sqlite-join-pair-receipt.test.mjs
```

#### Review your own exported row pairs independently

Prepare the approved pair roster independently and export the observed
join's actual stable left and right row IDs. Both files are JSON arrays
of two-element string arrays, e.g.:

```json
[["left-record-1","right-record-1"],["left-record-3","right-record-3"]]
```

```sh
node sqlite-join-pair-receipt.mjs approved.json observed.json --require-approved-sha256 "$APPROVED_SHA256"
```

The command compares unique pair membership without regard to row order,
reports missing approval positions, unexpected observation positions and
duplicate observation positions (zero-based), plus both input hashes. It
does not print row IDs, execute supplied SQL or modify a database. Exit
0 means exact membership, 1 mismatch and 2 unavailable. Use only a closed
inner-join result with independent, unique stable identifiers; repeated
identical pairs are a mismatch. Up to 4,096 rows and 1 MiB per file are
supported; the approved pin checks independently obtained exact bytes.
This is not an outer-join/null policy, a cardinality estimate, a proof
of complete extraction or a substitute for approving the relation.

#### Check actual CSV exports without hand-converting them to JSON

For a practical SQLite or other SQL export, keep the independently
approved pair inventory and the observed query export as CSVs. The
default header names are left_id and right_id; column order can differ.
Additional columns are allowed but not emitted. Use literal stable text
IDs rather than numerical values:

```csv
left_id,right_id
00017,9007199254740993
```

```sh
python -S -B sqlite-join-pair-csv.py approved.csv observed.csv --require-approved-sha256 "$APPROVED_CSV_SHA256"
# For differently named fields:
python -S -B sqlite-join-pair-csv.py approved.csv observed.csv --left-column source_id --right-column target_id
```

The [CSV adapter](sqlite-join-pair-csv.py) reads the native Python comma
and quote dialect from UTF-8 (optional leading BOM), preserving spaces,
leading zeros, large integer spellings and embedded quoted newlines.
It projects only the selected columns into temporary JSON and invokes
the same Node receipt. The output binds both actual CSV byte hashes plus
the projected pair hashes. The independently approved CSV pin is checked
before reading the observed file. No source file is changed. Exit
0 matches, 1 differs and 2 is unavailable. It rejects duplicate
or ambiguous headers, malformed row widths, empty selected identifiers,
invalid UTF-8 and excessive input. It does not infer spreadsheet types,
execute formulas, certify complete extraction, or support arbitrary
CSV dialects or outer joins. Python 3.12 and Node 24 are the tested
runtime pair.

The [native SQLite CSV delivery test](test_sqlite_join_pair_csv.py)
exports five actual or deliberately altered equal-count results with
BOM, CRLF, quoted commas/newlines, quotes, leading zeros, CJK and
a value above JavaScript's safe integer range. Correct/reordered
columns match; wrong relationship, duplicated pair and lost zero
prefix all fail. The additional six malformed/pin cases fail closed.
Run `python -S -B -m unittest test_sqlite_join_pair_csv -v`.

## Equal local datetimes can identify different event instants

During an autumn clock rollback, two events can have the same local
time and same ZoneInfo zone but different UTC offsets. Actual Python
3.12 datetime comparisons with the same ZoneInfo instance treat
both as equal; subtraction is zero and a set retains only one key.
In three fictional native controls (New York, Berlin, Lord Howe),
the UTC differences are 3600, 3600 and 1800 seconds respectively.
This is documented datetime wall-time behavior, not a defect claim.
A deduplication or export keyed by local time can lose an event even
though a schema or a row count still looks reasonable.

```sh
python -S -B instant_receipt.py approved.csv observed.csv --require-approved-sha256 APPROVED_HASH
```

Each UTF-8 CSV must have exactly the header `id,timestamp`, one
unique stable ID per event, and explicit numeric UTC offset or Z.
For example `a,2025-11-02T01:30:00-04:00` and
`b,2025-11-02T01:30:00-05:00`. The receipt compares the exact
UTC instant per ID independent of row order or formatting-equivalent
offsets, returns only hashes and counts, and never modifies files.
Exit 0: same roster and instants; 1: missing, unexpected or changed
instants; 2: unsupported/ambiguous input or wrong independent pin.
Rejects naive local timestamps, unknown offset -00:00, sub-microsecond
precision and duplicates. Limits: 50,000 records, 8 MiB per input;
not validation of source timezone policy, event chronology, clock
accuracy or an arbitrary CSV dialect.

```sh
python -B instant_fold_replay.py
python -S -B -m unittest test_instant_receipt -v
```

The native replay needs an IANA timezone database (CI pins tzdata
2026.6), but the receiver CLI only needs Python 3.12 standard library.
[Observed native controls](observed-instant-fold.json).

### Recover explicitly disambiguated local exports, not guessed instants

Actual pandas 2.2.3 preserves both timezone-aware fold events.
`tz_localize(None)` instead produces two identical local timestamp
values, while `tz_convert(None)` produces two distinct UTC values.
The native replay proves this in the three timezones above.
These operations have different intended semantics.

For an export where the zone and fold are independently known:

```sh
python -B local_event_resolve.py approved-local.csv --require-source-sha256 SOURCE_HASH --out normalized.csv
```

Input header: `id,local_timestamp,zone,fold`. The timestamp must be
naive ISO local time with up to six fractional digits. Zone is an IANA
key; fold is 0, 1 or empty. For genuinely ambiguous times, both possible
instants round-trip; no choice is made without explicit fold evidence.
Nonexistent times and an impossible fold are also refused. The report
counts unresolved rows, and a fresh UTC CSV is produced only when
every row resolves. The input and existing destinations are not
modified. The resulting two-column file can be independently checked
by `instant_receipt.py`. Exit 0 all resolved; 1 unresolved rows;
2 invalid/unavailable evidence or existing destination.
Requires suitable local zoneinfo data; pin the timezone database
separately for real reproducibility. A known source hash does not
authenticate its asserted zone or fold semantics.

```sh
python -B local_event_native_replay.py
```

[Native results](observed-local-event.json) include three actual
pandas conversions, three successful independent UTC receipts,
three normal no-fold cases, nine ambiguous/gap/impossible-fold
refusals, and wrong pin/existing destination controls.

### One-command event-delivery acceptance trial

```sh
python -B try_event_delivery.py
```

Requires Python 3.12 and IANA timezone data (native CI uses pinned
tzdata 2026.6). No pandas or API is needed for this trial. In a
temporary directory, generate 10,000 explicitly disambiguated
synthetic events and an independently constructed UTC approval,
using the fixture's supplied offsets rather than the resolver.
The positive delivery matches all values. One deliberately wrong but
plausible fold choice passes resolution while the independent delivery
receipt rejects its single changed instant without a row-count change.
An absent fold and a nonexistent local clock time are refused before
output. The original and approval bytes are preserved. This is a
workflow test, not proof of the historical truth of an input timestamp.
Use `--events 4` for a tiny trial or `--json` for the machine-readable
result. [Recorded outcomes](observed-event-delivery-trial.json).

## Grouped integer summaries can preserve row count but lose the total

Optional [group mean and denominator receipt](GROUPED-MEAN-RECEIPT.md) verifies the rounded binary64 mean and the missing result for zero contributors.

[pandas grouping](https://pandas.pydata.org/pandas-docs/version/2.2.3/reference/api/pandas.DataFrame.groupby.html)
and [grouped sum](https://pandas.pydata.org/pandas-docs/version/2.2.3/reference/api/pandas.core.groupby.DataFrameGroupBy.sum.html)
offer independent null-key and minimum-count policies. Exact integer
range is another boundary. In a real pandas 2.2.3 experiment with eight
original rows, nullable string keys, and nullable Int64 values:

- Default grouping reports six rows, loses the missing-key group,
  assigns zero to an all-null group and wraps a positive integer sum.
- Including missing keys restores all eight rows, but two group totals
  remain wrong for the selected policy.
- Setting `min_count=1` preserves the all-null total as null, but
  the 64-bit total still wraps from 9223372036854775808 to
  -9223372036854775808. Every row and group count now matches.
- Explicitly summing Python integers by group preserves the full total.

For a narrow exact aggregation acceptance policy:

```sh
python -S -B grouped_integer_receipt.py approved.csv summary.csv --require-source-sha256 HEX
python -B -m examples.pandas_group_receipt_replay
```

The approved UTF-8 CSV header is `group,amount`; the summary header
is `group,row_count,value_count,amount_sum`. Exact string group IDs
remain distinct, including the empty string. The reserved literal
`\N` denotes a null key or amount; an all-null group has a null sum.
Other amounts are canonical signed decimal integers (at most 40 digits).
The receipt independently recomputes arbitrary-precision non-null sums
and counts every row by its exact group. It rejects missing or extra
groups, duplicate keys, count or value drift, wrong source pins and
noncanonical integer syntax. Output gives missing first-seen group
ordinals, changed fields and counts, without group labels or member
values. Row reorder of the summary does not matter. Equal-row-and-sum
aggregate summaries are not proof of per-row membership or correct
grouping business rules. No input modification, installation or network
is required by the receipt itself.

[Native pandas outcomes](examples/pandas-group-receipt-observed.json).
Independent 10,000-row closed-form control verifies 100 totals larger
than int64. This is a specific pandas 2.2.3 experiment and caller-declared
null/sum semantics, not a claim about every pandas version or a report
of a new upstream defect.

### Produce and review a multi-column exact summary

For a report requiring an independently declared complete category roster, including unobserved groups, see the [categorical roster receipt](CATEGORICAL-ROSTER-RECEIPT.md). It distinguishes real zero sums from no observations across two actual pandas versions.

The machine-readable `grouped_integer_table.py` command generalizes the
fixed-column receipt to one through eight explicitly ordered text keys
and a named, canonical integer amount field. Extra source columns can
remain present without being part of aggregation. Keys are actual
tuples, not delimited joined strings. Source headers must be unique;
summary columns are the chosen keys followed by row_count, value_count,
and amount_sum. Null token and exact integer rules remain unchanged.

```sh
python -S -B grouped_integer_table.py export source.csv --group-key team --group-key period --amount cents --require-source-sha256 HEX --out fresh-summary.csv
python -S -B grouped_integer_table.py review source.csv received-summary.csv --group-key team --group-key period --amount cents --require-source-sha256 HEX --require-policy-sha256 POLICY_HEX
```

Export validates the source first, orders groups deterministically,
uses Python arbitrary-precision integers and checks a CSV parse
round-trip before exclusive creation. The receipt exposes the grouping
policy SHA-256; supply an independently approved policy digest to
reject changed key selection/order or amount column. The flags remain
explicit, and a successful match does not prove that the business
grouping choice was correct. Keys can contain delimiters and line
breaks. The output is machine-readable exact text, not a sanitized
spreadsheet file: untrusted text should not be opened as formulas.
Do not import it with implicit numeric or NA coercion.

```python
# pandas text-preserving receiver
df = pd.read_csv("fresh-summary.csv", dtype=str, keep_default_na=False)
```

A native pandas 2.2.3 experiment demonstrates seven exact composite
groups versus six naive delimiter-joined groups; downstream default
CSV parsing fails the receipt, while the explicit text receiver and
independent Python-int totals from native tuple grouping both pass.
The original source and generated file remain unchanged after a
refused replacement. [Recorded native trial](examples/pandas-group-table-observed.json)
and independent 10,000-row/200-tuple closed form test.

### Verify the members, not just the sums

A native pandas 2.2.3 example sorts a lookup and resets its index before
assigning the group column. All four member assignments become wrong,
yet both group counts and integer sums are exactly right. Joining on
the explicit unique row ID instead restores every assignment.

```sh
python -S -B grouped_membership_receipt.py approved.csv observed-members.csv --identity id --group-key team --group-key period --amount cents --require-source-sha256 HEX
```

The observed CSV must be independently obtained at the actual grouping
boundary with header `id,team,period,cents` in this example. Exact
nonempty unique text IDs (no null IDs), key tuples and canonical integer
values are verified, regardless of row order. The receipt reports
changed fields and zero-based source row ordinals, missing and unexpected
members; malformed or duplicate identity evidence is refused. Optionally
pin the membership policy using `--require-policy-sha256`. A summary
alone cannot establish membership, and fabricating the observed file
from the approved source is not evidence of the producer's behavior.

[Actual pandas replay](examples/pandas-group-membership-observed.json).
A separate 10,000-row synthetic regression swaps equal-value members
between both groups without changing totals.

## Fractional time windows can preserve inputs and change rolling aggregates

A [native pandas report](https://github.com/pandas-dev/pandas/issues/73323)
describes truncation of fractional window lengths on coarse datetime
units; upstream already has [a candidate correction](https://github.com/pandas-dev/pandas/pull/73324).
Our independent pinned pandas 3.1.2 / NumPy 2.5.5 trial includes duplicate
timestamps, integer cancellation, three coarse units and exact ns
conversion. Across 18 actual rolling operations, each coarse fractional
case changes three window counts and two sums, while exact-width cases
and all ns controls match the integer oracle. A sum alone misses one
wrong window per coarse case.

An independent read-only acceptance check for one approved, nondecreasing
time-series CSV:

```sh
python -S -B rolling_integer_receipt.py source.csv observed.csv --window-ns 1500000000 --require-source-sha256 HEX
```

Source header: `id,timestamp_ns,value`; observed header:
`id,window_count,window_sum`. Each row has a unique literal ID and
canonical decimal integers. The explicit trailing window is
`(t-window,t]`, ending on the current approved row; earlier rows with
the same timestamp are included, later duplicate-timestamp rows are
not. The oracle uses exact Python integers and a linear deque. It
verifies count and sum by identity, refusing missing/extra/duplicate
rows or invalid input. No raw IDs or amounts in the report. It is not an
EWMA, float, missing-value, centered, grouped, or other closure checker;
do not convert unrepresentable dates to nanoseconds just to use it.

Two standard-library tests exhaust 11,340 small window configurations
against a separate quadratic oracle and exercise 10,000 large-integer
rows, reordered receiver output and mismatches. Reproduce the actual
native comparison after installing the two pinned packages:

```sh
python -B -m examples.pandas_rolling_receipt_replay
```

The repository stores the observed results, not the upstream fix or
real user data. No new upstream PR is necessary.

## Grouped rolling covariance: verify the owner, not only the number

[pandas issue #73279](https://github.com/pandas-dev/pandas/issues/73279)
reports interleaved groups producing wrong rolling covariance/correlation;
[PR #73315](https://github.com/pandas-dev/pandas/pull/73315) is already
an upstream candidate. Our independent pandas 3.1.2 / NumPy 2.5.5
test keeps the two within-group sequences unchanged and varies only the
six interleavings and group-sort flag. **7 of 12** results fail exact
group/row covariance acceptance; all 12 independently computed
per-group controls pass. Some finite values appear under the wrong
group label. Merely comparing an unordered list of finite values
would not detect that association error.

```sh
python -S -B grouped_covariance_receipt.py source.csv observed.csv --window 2 --require-source-sha256 HEX
```

Source CSV: `id,group,x,y` with unique IDs, literal nonempty group
names and integer paired values. Observed CSV:
`id,group,cov_num,cov_den`, exact rational sample covariance (ddof=1),
or both covariance fields `\N` until the last-N within-group window
is full. The oracle uses bounded per-group deques and integer sums,
then exact rational arithmetic. Observed order can differ; both source
identity and group owner must agree. `--allow-null-cross-group` is an
explicit policy accepting only null placeholders associated with an
existing ID and a different existing group; nonnull cross-group
values still fail. Default rejects all unexpected rows.

This is an exact-rational, full-window covariance check: not a tolerant
float comparison, correlation check, missing-value policy or
arbitrary windowing library. For the native fixture values are exactly
representable binary fractions; the converter retains their exact
observed values, not rounded guesses. Two standard-library tests
compare 768 small cases against an independent centered-deviation
oracle and exercise 10,000 interleaved large-integer rows.

```sh
python -B -m examples.pandas_group_covariance_replay
```

Run the native replay with the pinned pandas/NumPy versions above.
No real user data or upstream library patch is bundled.

### Exact mixed int64 / binary64 membership receipt

Filtering identifiers or nanosecond timestamps with mixed integer and float
arrays can silently admit the wrong rows. In actual NumPy 2.5.5,
[#33843](https://github.com/numpy/numpy/issues/33843)'s no-match example
returns one false positive with both the default and explicit sorting paths.
A second control with the exact float value of an epoch-scale integer also
matches its neighboring integer, which is not equal to that float.

The [native replay](examples/numpy_mixed_membership_replay.py) runs eight
input pairs through both paths: ten of sixteen masks differ from Python's
exact cross-type numeric equality. Signed endpoints, duplicate/order
controls, fractions, infinities, NaN, signed zero and empty lookup are covered.
The receipt reports the actual false-positive and false-negative **positions**,
including equal-count masks selecting different rows.

The [standalone receipt](mixed_membership_receipt.py) uses only the Python
standard library. An independent, preapproved source contains canonical
decimal int64 strings and binary64 `float.hex()` strings (not rounded JSON
numbers). An observed mask is tied to that source's SHA-256. Example:

```python
import json, hashlib
from pathlib import Path
schema = "digitwitness.int64-binary64-membership.v1"
base = 1700000000000000000
source = json.dumps({"schema": schema, "integers": [str(base), str(base+1)],
                     "binary64": [float(base).hex()]}).encode()
pin = hashlib.sha256(source).hexdigest()
Path("approved.json").write_bytes(source)
# Replace this example mask with the actual producer's positional mask.
Path("observed.json").write_text(json.dumps(
    {"schema": schema, "source_sha256": pin, "mask": [True, True]}))
print(pin)
```

```sh
python -S -B -m mixed_membership_receipt approved.json observed.json --require-source-sha256 <printed-pin>
```

Exit 0 = exact positional agreement; 1 = mismatch; 2 = invalid evidence.
The example returns 1 with false-positive ordinal 1. This is numeric equality
between an original int64 and the exact supplied binary64 value, not recovery
of a decimal identifier lost **before** binary64 conversion. The caller must
preserve the original approved rows and observe the real producer mask; the
receipt does not prove that independently by itself.

Reproduce the pinned [actual results](examples/numpy-mixed-membership-observed.json)
with NumPy 2.5.5 and `python -B -m examples.numpy_mixed_membership_replay`.

#### Verify actual NPY artifacts without NumPy or JSON conversion

The same exact membership check can consume the two **original approved**
NumPy arrays and the actual delivered mask as files. This avoids exporting
large integer identifiers through a JSON or spreadsheet conversion first.

```sh
python -S -B -m npy_membership_receipt approved-int64.npy approved-float64.npy actual-mask.npy \
  --require-integers-sha256 <approved-integer-file-digest> \
  --require-floats-sha256 <approved-float-file-digest>
```

The verifier uses the standard library, with no pickle loading, NumPy import,
network, rewriting, or data disclosure. It supports only bounded
one-dimensional NPY v1/v2 primitive arrays: signed int64 and float64 in either
byte order, plus a canonical bool mask. Header schema, duplicate keys, payload
extent, dtype, shape, and original file digests are checked independently.
Other NPY formats and noncanonical bool bytes fail closed (exit 2).
A mismatched mask exits 1, with false-positive and false-negative ordinals;
exact agreement exits 0. The source digests must come from original approved
arrays, not from the candidate's own claims.

The [actual NumPy replay](examples/numpy_npy_membership_replay.py) writes all
eight combinations of integer/float byte order and NPY v1/v2 using
`numpy.lib.format.write_array`. NumPy 2.5.5 falsely selects two neighboring
large integer IDs in each combination; the exact independently generated bool
control passes all eight. See the [recorded outcomes](examples/numpy-npy-membership-observed.json).

```sh
python -B -m examples.numpy_npy_membership_replay
python -S -B -m unittest test_npy_membership_receipt -v
```

**Try without installing anything:** from a source checkout or extracted ZIP,
run this one command with Python 3.10+:

```sh
python -S -B try_npy_membership.py
```

It generates 10,000 synthetic epoch-scale integer IDs and twenty binary64
lookup values in a temporary directory with mixed Unicode/space filenames.
Exact equality selects twenty IDs; an intentionally rounded candidate
selects 5,012. The real verifier identifies all 4,992 extra selections,
rejects an equal-count wrong-row mask, and refuses three malformed or
unapproved inputs. All source files are checked unchanged; only temporary
fixtures are used. No dependency, downloads, or private input is needed.
This rounded demonstration is an illustrative producer, separately from
the eight actual NumPy replay groups above. Machine-readable output is
available with `--json` and compared to the
[recorded trial](observed-npy-membership-trial.json) in CI.

### ORC timestamp fraction portability (limited raw-stream audit)

[Arrow #56394](https://github.com/apache/arrow/issues/56394) reports
negative fractional timestamps being written to an unsigned ORC stream.
The [ORC v1 specification](https://orc.apache.org/specification/ORCv1/)
defines that stream as unsigned nanos within a second. Our actual
PyArrow 27.0.0 / PyORC 0.12.0 replay generates 24 uncompressed single-row
files from 12 synthetic microsecond values. Five Arrow files have
out-of-range raw fractions even though both native readers return the
original timestamp. All PyORC fractions are in range, but two PyORC
files just before the epoch read back with the wrong timestamp in both
readers. **Range validity is not proof of timestamp fidelity.**

```sh
python -m pip install pyarrow==27.0.0 pyorc==0.12.0
python -m examples.orc_fraction_replay
python -S orc_fraction_receipt.py file.orc
```

The dependency-free audit is intentionally narrow: uncompressed ORC
0.12, a single flat timestamp column, non-null rows with no PRESENT
stream, direct-v2 short-repeat or direct bit-packed SECONDARY runs,
16 MiB file and one million row limits. It reports exact out-of-range fractional values'
count and first row ordinal without printing timestamps. Exit 1 means
out-of-range fractions; 2 means unsupported/invalid input, not a clean
result. Exit 0 covers this range invariant only, not timestamp seconds,
timezones, reader agreement or general ORC validity. No input is changed.
The native evidence is in [the replay report](examples/orc-fraction-observed.json).

### Arrow nullable signed integer conversion without a float intermediary

[pandas #73322](https://github.com/pandas-dev/pandas/issues/73322)
reports large Arrow integers changing during conversion to pandas
nullable Int64. Our independent native replay uses synthetic integer
boundaries and actual pandas 2.2.3 / Arrow 25.0.1 and pandas 3.1.2 /
Arrow 27.0.0 (NumPy 2.3.5 and 2.5.5 respectively).

On both version combinations, one logical 4,096-row column containing
nulls loses exactness in 1,890 non-null values, whether it is one Arrow
array or eight chunks. Removing nulls makes the baseline exact in the
observed control. The small positive-only fixture changes one value;
other controls, including a negative-only fixture and mixed signed
extremes, remain exact. The behavior is not unconditional.

For small inputs the observed `pd.array(array.to_pylist(), dtype="Int64")`
control is exact. For a bounded plain Arrow int64 input, use the
copying buffer adapter, which reads little-endian integer slots and
the validity bitmap with slice offsets, without materializing a
Python list or floating-point values:

```python
from arrow_int64_exact import exact_integer_array
# arrow_column is a pyarrow Array or ChunkedArray of signed int64.
# Preserve the original index explicitly when constructing a Series.
safe = exact_integer_array(arrow_column)
```

It returns a pandas IntegerArray, not a Series. The input is not
modified; output owns independent values and mask. Null slots are
initialized to zero and masked; no inference from their raw bytes.
Other Arrow types and more than one million rows are refused. This
is not a general pandas cast, performance claim or upstream patch.
[2.2.3 evidence](examples/arrow-nullable-int64-223.json) and
[3.1.2 evidence](examples/arrow-nullable-int64-312.json) report 24
cases each. The separate native checker verifies 2,736 chunk/offset
layouts per version, copy isolation and refusal controls.

```sh
python -m examples.arrow_nullable_int64_replay
python -m examples.arrow_int64_exact_checks
```

### Nullable Int64 handoff in JavaScript

[Arrow JS validity replay and copying adapter](studies/arrow-js-validity/README.md):
raw typed output can preserve every 64-bit slot while dropping null semantics
and sometimes sharing its source buffer. Native Apache Arrow 21.2.0 tests
4,800 slice/chunk layouts. The bounded adapter keeps owned integer values,
an explicit validity bitmap and exact decimal-string/null JSON handoff.

## Structured time: parser acceptance is not representation fidelity

[OpenAI Java #1579](https://github.com/openai/openai-java/issues/1579)
reports schema/parser disagreement for Java time and scalar types.
The [native Java 21 probe](examples/java-structured-time) loads the
actual SDK runtime 5.12.0 JAR (resolved via core) with its SHA-256 verified, invokes its
existing schema generator and JSON response parser reflectively, and
uses 24 invented value fixtures over 11 Java types. No provider calls
or generated model answers.

The independent bounded schema check (ordinary date/time/date-time
subset with explicit offsets and exactly the observed object shape)
finds 14 disagreements between schema acceptance and actual parsing.
LocalTime's offset-bearing examples fail parsing; LocalDateTime with
Z parses and removes the Z. YearMonth, MonthDay, Currency and
ZoneOffset accept scalar strings while their generated schemas describe
objects. The probe also tests a **separate** outcome: actual successful
OffsetDateTime and ZonedDateTime parses normalize the fixture to UTC.
The intended instant is retained, but the wall-clock value, original
offset and (for the named Denver sample) original zone label are not.

These results are scoped to the pinned SDK, mapper and synthetic
inputs. They are not a complete JSON Schema/RFC3339 validator,
provider behavior, a model-quality test or an upstream fix.

```sh
python -S -B time_projection_receipt.py approved.json observed.json --require-contract-sha256 PIN
```

Contract: `{"schema":"digitwitness.time-projection.v1","source":"2027-03-14T18:15:00-06:00","policy":"instant"}`.
Observation: `{"value":"2027-03-15T00:15Z"}`. This passes instant
identity but fails `wall_offset`. Named source+observed regions can
be checked with `zone_identity` (requires IANA zone data); region and
offset must agree at that instant. Explicit offset required; unknown
-00:00, missing offset and invalid time are unavailable rather than
silently normalized. Fractional precision capped at six digits; no
leap seconds, full timezone scheduling or arbitrary date formats.
Only equality flags are printed. Exit 0 match, 1 mismatch, 2 invalid.

```sh
cd examples/java-structured-time
mvn -B -DincludeScope=runtime -Dmdep.outputFile=classpath.txt org.apache.maven.plugins:maven-dependency-plugin:3.8.1:build-classpath
java --class-path "$(cat classpath.txt)" Probe.java > raw.json
python -B review_probe.py raw.json
```

[Recorded native projection outcomes](examples/java-structured-time/observed.json).

### Check SQLite restoration of exact scalar values

Successful SQL restoration and `PRAGMA integrity_check` do not establish
that the original values survived. On Python 3.12.16 / SQLite 3.55.0,
a native `iterdump()` followed by `executescript()` restored all eight
fictional rows and passed integrity checking, yet truncated three TEXT
values containing U+0000. The same eight rows survived the native
`Connection.backup()` path, including a BLOB with the same bytes as one
TEXT value, NULL, empty text, and ordinary quoted text. SQLite documents
[this dump limitation](https://sqlite.org/nulinstr.html); this is not a
claim of a new SQLite defect or that every dump tool has this behavior.

Verify an independently approved original against a restored database:

```sh
python -S -B sqlite_text_restore_receipt.py original.db restored.db --table records --key id --column value
python -S -B -m unittest test_sqlite_text_restore_receipt -v
```

Only an explicitly selected ordinary UTF-8 main table and single INTEGER
primary key are supported. TEXT and BLOB use stored UTF-8/blob bytes;
INTEGER uses exact signed 64-bit bytes and REAL uses the binary64 value
read through SQLite (not the physical page encoding). NULL is distinct
from empty text/blob. Storage class makes INTEGER 1 distinct from REAL
1.0, TEXT "1", and BLOB with byte 0x31. Signed zero is distinguished
when it survives SQLite's storage and read path. The report contains
counts only, including missing/extra keys.

Run an installation-free fictional trial with the actual native dump,
file backup, and a deliberately changed large integer:

```sh
python -S -B try_sqlite_restore.py
```

On the tested runtime all three databases pass integrity checking;
SQL dump loses embedded NUL text and negative-zero sign, backup
matches all nine rows, and the deliberate one-unit integer change
is rejected. Dump quoting and numeric behavior may vary by SQLite
version; the trial reports the actual installed behavior.
Exit 0 matches the selected observations, 1 means a mismatch, and 2 means
unavailable or unsupported. The read-only snapshots are separate, so
provide quiescent independently approved files, including relevant
SQLite auxiliary files. Limits: 100,000 rows, 1 MiB per value, 64 MiB
total value bytes per database. This is not a full database, schema,
transaction, security or backup certification.

## SQLite restore: identical current rows can allocate previously used IDs

A successful integrity check and equality of current keys are not
proof that an AUTOINCREMENT table retained its allocator history.
Actual SQLite 3.55.0 via Python 3.12.16: a fictional task table allocated
IDs 1–10 and then kept only IDs 1–2. An ordinary schema-and-current-rows
restore recreates the exact SQL and all remaining rows, but does not
recreate the `sqlite_sequence` high-water mark. Native backup and native
SQL dump preserve it in the controlled fixture.

| Restore method | Integrity check | Current rows | Next generated ID |
|---|---|---|---:|
| SQLite backup | ok | identical | 11 |
| SQLite iterdump | ok | identical | 11 |
| DDL + surviving rows | ok | identical | 3 |

The test also covers an emptied table with prior IDs, and a table
that has never allocated an ID. All nine native restores are checked;
the next ID is independently observed by inserting into a fresh
in-memory backup of each fixture, never into the reviewed databases.

```sh
python -S -B sqlite_sequence_receipt.py approved.db restored.db --table tasks --key id
python -S -B -m unittest test_sqlite_sequence_receipt -v
```

Use trusted, settled database snapshots and an explicitly selected
ordinary AUTOINCREMENT rowid table with a single integer primary key.
The read-only receipt compares SQL declaration, ordered current key
roster, and literal selected `sqlite_sequence` row independently.
Missing and explicit zero are distinct; malformed or duplicate
allocator records are unavailable. It does not report key values,
sequence values or other table data. The comparison is exact rather
than semantic schema equivalence. It does not validate all rows,
triggers, foreign keys, concurrent changes, or future behavior outside
the tested fixture, and does not edit or repair the database. Exit 0
matches, 1 differs, 2 unavailable.

### Chunked scientific aggregations can change the statistic

[Exact population excess kurtosis receipt](ARROW-KURTOSIS-RECEIPT.md): independent streamed integer moments and actual Arrow chunk-boundary replay.

### Parquet pruning bounds can disagree with the actual rows

See also the [Parquet metadata sidecar receipt](PARQUET-SIDECAR-RECEIPT.md) for approved source order, original schema and row-group metadata delivery.

A correct-looking Parquet footer can cause a filtered query to omit rows
even when every data-page byte and the full decode are unchanged.
Native PyArrow 25.0.1 and 27.0.0 replay: six fictional signed INT64
values in three row groups; changing only the two stored min/max copies
of the middle group's footer to a deliberately wrong interval yields
two filtered rows instead of four. A full decode still has six exact
values. A deliberately wider conservative interval returns all four
and passes the containment receipt; it is not treated as corruption.
This is a deliberately inconsistent synthetic footer, **not** a claim
that PyArrow normally emits faulty statistics.

```sh
python -B parquet_int64_stats_receipt.py delivered.parquet --column value --require-sha256 HEX
```

The pin must identify the independently selected input bytes. The
receipt decodes the selected column row-group by row-group without
predicate pruning, compares the stored min/max containment and any
declared null count, and reports row-group locations without emitting
values or bounds. Missing required evidence is unavailable, not a
clean pass. Exit 0 all checked evidence covers actual rows, 1
contradiction, 2 missing or unsupported evidence. Direct ordinary
signed INT64 or unsigned UINT64 only (no nested/date or arbitrary floating-point
statistics); bounded to 32 MiB stored bytes, one million rows and 256
row groups. For trusted settled files only, not a sandbox for hostile
compressed input. No page-index, bloom-filter, general Parquet validity
or all-engine query correctness claim.

```sh
python -B -m examples.parquet_int64_stats_replay
python -B -m unittest examples.test_parquet_int64_stats_native -v
```

Requires PyArrow. The footer-only negative control, wider bounds, no
statistics, all-null group and wrong pin are independently exercised.

#### Unsigned IDs and null-count pruning are separate failure modes

The same receipt now preserves exact unsigned 64-bit bounds beyond
2^63, without treating them as signed integers or binary floats. A
separate native synthetic UINT64 fixture spans 7 through 2^64−41:
changing only the middle row-group's declared bounds from above 2^63 to
31–43 retains all six data values but loses two of four expected
filtered rows. Another fixture retains correct min/max and payload;
changing just the declared null count from 1 to 0 makes the actual
`IS NULL` query lose its one row. Both PyArrow 25.0.1 and 27.0.0
reproduce the cases, with independent checks identifying the specific
bounds or null-count contradiction. No claim that PyArrow produces these
deliberately inconsistent metadata fields in ordinary writing.

```sh
python -B -m examples.parquet_pruning_extended_replay
python -B -m unittest examples.test_parquet_pruning_extended_native -v
```

A public positive control for *unavailable* evidence is Apache's
[pinned alltypes_plain.parquet fixture](https://github.com/apache/parquet-testing/blob/dd09f3582a7aa86ad6cc6d8445972c845b7b9698/data/alltypes_plain.parquet).
The `bigint_col` decoder returned all eight rows in both PyArrow
versions, but its row group did not declare min/max or null count.
The receipt returns exit 2 (unavailable), not a claim that the file
is invalid. The exact fixture SHA-256 is
`12a618d20a59ee0967fef45e7ec1ff6d451e724838edc1bbeac780ca15e8fcc4`.

### Nullable CSV delivery: quoted empty is not null

When the producer explicitly uses a nullable CSV dialect, unquoted empty fields
mean null and `""` means empty text. Simply counting rows or comparing ordinary
CSV reader output misses policy changes. This is **not** a general inference of
null semantics from arbitrary CSV: the sender must declare the dialect.

Try the dependency-free verifier (Python 3.12+):

```sh
printf '[[null,""],["NA","a,b"]]' > expected.json
printf ',""\r\n"NA","a,b"\r\n' > received.csv
python nullable_csv_receipt.py expected.json received.csv --width 2
```

The receipt preserves literal CRLF and quotes inside fields, reports differing
cell coordinates (1-based), and checks the row count. It accepts only UTF-8,
fixed-width records with at least two columns, quoted strings, bare empty nulls,
doubled quotes and CRLF record endings. Invalid input exits 2, a mismatch exits
1, an exact match exits 0. Header treatment and null conventions are explicit:
if a header is supplied it is an ordinary expected row. The input is read into
memory; this is not a streaming CSV reader.

Independent calibration: Python 3.12.16's `csv.QUOTE_NOTNULL` writer produced 100
two-cell rows (all pairings of ten text/null values, including Chinese text,
quotes and embedded line endings). PyArrow 25.0.1 read **81/100** exactly with
`quoted_strings_can_be_null=True` and **100/100** with it set to `False`; both
read 100 rows. The verifier matched all 100 without a dependency. Ordinary
Python CSV reading returned identical empty strings for both null and empty.
Run `python -m examples.nullable_csv_replay` with PyArrow installed to reproduce
the independent reader comparison. These are dialect-specific results, not
claims about arbitrary CSV or every parser version.

### Parquet category order is not decoded row identity

[PyArrow's writer options](https://arrow.apache.org/docs/25.0/python/generated/pyarrow.parquet.write_table.html)
separately control the stored Arrow schema and dictionary encoding.
Eight native round-trips (PyArrow 25.0.1, pandas 2.2.3) of an original
categorical column, including one unobserved category and a null,
preserve every decoded row. Only the two cases retaining both schema
and dictionary match the original category order and ordered flag.
Disabling dictionary encoding while preserving the Arrow schema
reconstructs a shorter, reordered dictionary; disabling schema
retention returns plain strings. Six native stable sort orders differ.

```sh
python -B arrow_dictionary_domain_replay.py
python -S -B -m unittest test_dictionary_domain_receipt
python -B arrow_dictionary_domain_replay.py --capture received.parquet --column grade > observed.json
python -S -B dictionary_domain_receipt.py approved.json observed.json --require-approved-sha256 SHA256
```

The approved capture uses the same `domain`, `ordered` and decoded
`values` shape but must come from a separately retained source.
The acceptance report contains counts and matches, not the row values.
The optional native capture is limited to trusted small single-chunk
Parquet columns; it emits values locally, does not mutate the file,
and is not a general Parquet or category-reconstruction tool.

### Nullable nested integer conversion

[Native Arrow/pandas list replay](NESTED-INTEGER-RECEIPT.md): eight
explicitly restored schemas still contain changed integers; 24/24
Arrow-backed round trips preserve the tested declaration and rows.

#### Stream exact NPY membership without materializing row lists

The development receipt now validates the same NPY headers and payload
extents, then reads the approved integer and floating-point payloads
through memory views. It constructs the exact set of integer-equivalent
lookup values, counts the actual and expected mask values while
iterating the integer array, and retains only mismatch ordinals. The
public `array()` helper still returns lists; all original admission
checks, signed widths and canonical boolean bytes remain required.

```sh
python -S -B benchmark_npy_membership.py
```

One direct previous/current source replay on actual NumPy 2.3.5
generated arrays (200,000 big-endian int64 values, 20 little-endian
float64 lookup values, independently computed mask) produced identical
full acceptance reports. Local traced allocations during the receipt
fell from 11,485,875 to 37,315 bytes, excluding the already retained
input bytes; the observed time was 1.339 to 0.580 seconds.
The optional dependency-free benchmark independently writes ordinary
synthetic NPY fixtures and compares a list-materialized reference to
the streamed receipt. Mismatch lists still consume memory proportional
to the actual discrepancies. These are local function measurements,
not whole-process RSS or a general NumPy performance guarantee.

[Exact epoch projection](POLARS-EPOCH-PROJECTION.md): independently preserve epoch seconds and nonnegative IDs before a native-unit narrowing.

[Parquet group-key pruning receipt](POLARS-HAVING-PRUNING.md): verify actual reader diagnostics separately from exact group aggregates.
