# Localized number ranges have their own information loss

Two exact endpoints can legitimately display as one approximate
number under a declared rounding policy. They can also collapse
because conversion to a JavaScript Number lost information before
formatting. These are different observations.

The optional range diagnostic independently formats two intended
fixed-point decimal strings with the declared locale/options, then
compares the captured typed endpoints and range-specific parts
(including each part's start/end/shared source). Later logical text
and accessibility-name captures are optional. It fails closed on a
runtime that cannot demonstrate the exact range string control.

```sh
node range-witness.mjs examples/range-rounded-integer.json
```

The capture is synthetic and does not contain visible or accessibility
tree observations. On Node 24.24.0 / ICU 78.3, in en-US with grouping
disabled and maximumFractionDigits 0:

| Intended or captured endpoints | Formatted range |
| --- | --- |
| Exact strings 9007199254740992 and 9007199254740993 | 9007199254740992–9007199254740993 |
| Those endpoints converted to Number | ~9007199254740992 |
| Exact 1.1 and 1.2 under the same integer rounding | ~1 |
| Exact 1 and 1 under the same rounding | ~1 |

The first comparison diagnoses input_coercion with endpoint value
change flags [false, true]. The third/fourth are normal rounding
behavior, not evidence of lost intended data. The actual integer
case was reproduced in en-US, fr-FR, ja-JP and ar-EG, including
different approximate signs and numeral systems. The appropriate
local approximation mark is not inferred from an ASCII heuristic.

The [ECMA-402 range parts specification](https://tc39.es/ecma402/2026/#sec-intl.numberformat.prototype.formatrangetoparts)
includes a source associated with each part. A synthetic mutation
assigning the start/end parts to shared preserves concatenated text
but changes the captured parts. DigitWitness reports formatter_parts
rather than treating that text equality as evidence of token alignment.

## Use and limit

The file contains exactly two intended endpoint strings in input,
two typed observations in arguments (same kind/text convention as
the scalar witness), and optionally parts, visible, accessible.
Supply captures from the same widget update. Omit unknown observations.
The report describes the earliest observed discrepancy, not a
specific application code path. Endpoint value flags can show
lost decimal-text precision even when the declared range rendering
is intentionally unchanged. It does not determine whether a single
approximate number is appropriate for a particular user interface,
measure visual glyphs, inspect an accessibility tree, or infer the
original exact endpoints from the displayed value. No real widget
or browser was tested. Keep capture data local if it is sensitive.

Exit 0 means a report was generated (even if it reports a difference);
exit 2 means invalid input or unavailable formatting.

```sh
node --test range-witness.test.mjs
```
