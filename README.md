# DigitWitness

**The screen and accessible name can agree on the wrong number. Where did
the number first change?**

DigitWitness compares five observations of a localized numeric widget:
the intended exact decimal, the typed formatter argument, the formatter's
parts, the text assembled by the visible layer, and the accessible name.
The first observed divergence is more actionable than a final string
inequality. This is a diagnostic tool, not another UI component or parser.

```sh
node --test
node probes.mjs
node intl-sweep.mjs
node diagnose-cli.mjs <<'JSON'
{"input":"9007199254740993","locale":"en-US","options":{"useGrouping":false},
 "argument":{"kind":"number","text":"9007199254740992"},
 "parts":[{"type":"integer","value":"9007199254740992"}],
 "visible":"9007199254740992","accessible":"9007199254740992"}
JSON
```

Both outputs in that example are wrong even though they agree. The replayed
argument no longer produces the declared formatter result, so the first
divergence is `input_coercion`. A changed argument that still renders
identically under the explicit rounding policy is **not** called a visible
error. Missing earlier evidence cannot be filled from later differences.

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
  normalization; it does not reconstruct an arbitrary IEEE-754 value.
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
