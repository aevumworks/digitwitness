# Literal replacement receipt

A successful spreadsheet or dataframe transformation can still change text that
was not approved for editing. In particular, a zero replacement limit should
preserve every row under this contract, and replacement text is never a regex
backreference.

This study was motivated by
[pandas #73397](https://github.com/pandas-dev/pandas/issues/73397). It does not
modify pandas or decide its upstream API semantics. The independently stated
contract has two case modes: exact sensitive matching or ASCII-only insensitive
matching (A–Z mapped to a–z, non-ASCII characters unchanged). The latter
requires a nonempty ASCII pattern. Both modes match nonoverlapping literal
strings from left to right; `n=-1` repeats all matches, `n=0` changes none and
positive `n` limits the replacements per row. Null remains distinct from empty
text. Row order does not affect identity.

## Try captured native outputs without pandas

Run `python -S -B try_literal_replace.py` from the source directory. It
replays two pinned actual captures and three explicit delivery controls per
version through the receipt CLI, without rerunning pandas. A producer error
remains unavailable (exit 2), not a fabricated receiver output. The trial
checks 18 verdicts and leaves both inputs unchanged.

## Actual native comparison

Run `python -B literal_replace_replay.py` with pandas, NumPy and PyArrow
installed. We compared pandas 2.2.3 and 3.1.2 (NumPy 2.3.5, PyArrow 25.0.1).
Each version ran 288 invocations, 12 synthetic rows each, across object,
string[python], and string[pyarrow]; three literal patterns, four replacement
strings, four limits, and both case flags.

| Version | Exact match | Different result | Error |
| --- | ---: | ---: | ---: |
| 2.2.3 | 180 | 72 | 36 |
| 3.1.2 | 180 | 72 | 36 |

All 144 case-sensitive invocations per version agreed. Of 72 zero-limit
invocations per version, 45 agreed, 18 changed output and 9 errored. These are
bounded synthetic cases rather than prevalence estimates. In particular,
case-insensitive literal replacement with a replacement containing a backslash
may follow regex replacement semantics despite the explicit literal contract.
The captured reports retain case parameters and changed row IDs. An error is
not counted as an observed wrong output.

## Use it on your own actual results (no pandas needed)

Save an independent, reviewed plan as `approved.json`:

```json
{"pattern":"a","replacement":"b","n":0,"case_mode":"ascii-insensitive","rows":[{"id":"r1","text":"aAa"},{"id":"r2","text":null}]}
```

Export actual receiver rows as `received.json`, e.g.:

```json
[{"id":"r1","text":"bbb"},{"id":"r2","text":null}]
```

Compute the approved file digest before transformation:

```sh
python -c "import hashlib; print(hashlib.sha256(open('approved.json','rb').read()).hexdigest())"
python -S -B literal_replace_receipt.py approved.json received.json --plan-sha256 YOUR_REVIEWED_DIGEST
```

Exit 1 identifies r1 as changed. Exit 0 requires all row IDs and literal
results to agree, including nulls. Exit 2 means invalid or unavailable data.
Duplicate, missing and extra receiver IDs fail acceptance; wrong approval pins
are rejected. Inputs are not changed, and actual text is not repeated in the
report. The tool limits rows, text size and aggregate expansion; it does not
execute a producer, normalize Unicode, interpret regex patterns, or judge
locale-dependent case folding.
