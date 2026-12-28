# Exact nullable Int64 handoff in Arrow JavaScript

[Apache Arrow JS #105](https://github.com/apache/arrow-js/issues/105)
already describes the null-to-raw-slot issue; this is an independent
handoff receipt and adapter, not a new upstream defect report. The
[Vector documentation](https://arrow.apache.org/js/current/classes/Arrow.dom.Vector.html)
also describes the conditional view/copy behavior of `toArray()`.

Installed Apache Arrow 21.2.0 (lockfile with package integrity) gives:

| logical row | raw typed-array slot |
|---|---:|
| 9007199254740993 | 9007199254740993 |
| null | 7 |
| 0 | 0 |

The hidden nonzero sentinel is deliberately authored under the null bit; it
is not evidence that production nulls commonly contain 7. Both one- and
two-chunk vectors return those raw slots. Mutating the returned typed
array changes the original single-chunk value in this fixture but not the
two-chunk original. The documented aliasing is not a new regression.

The native replay validates 4,800 combinations of logical length, slice offsets
and chunk splits (2,400 nullable, 2,400 all-valid). Direct raw typed output
disagrees with independently constructed nullable logical values in 2,380 of
2,400 nullable layouts; 20 contain no null in the selected slice. All-valid
controls agree. The copying adapter has zero logical mismatches and modifying
the copied values/mask never changes the source across these layouts.
[Exact observed report](observed.json).

## Independent bounded copy

```js
import {copyInt64Column, nullableDecimalStrings} from '../../arrow_int64_exact.mjs';
const copy = copyInt64Column(arrowInt64Vector);
// copy.values: owned BigInt64Array, masked slots initialized to zero.
// copy.validity: owned LSB-first packed bitmap (1 = valid).
const safeJSON = JSON.stringify(nullableDecimalStrings(copy));
// Exact signed decimal strings and null, never lossy JS numbers.
```

The adapter uses native logical iteration, requires plain signed Int64
metadata, validates every value and the declared length, and refuses more
than one million rows by default. No typed-array alias is retained. It is
not a generic Arrow serializer, IPC validator, or performance claim; the
caller still owns row identity, field names, schema metadata, and approved
data. Do not reinterpret the raw values buffer without the validity bitmap.

```sh
npm ci --ignore-scripts --prefix studies/arrow-js-validity
node studies/arrow-js-validity/replay.mjs
node --test arrow_int64_exact.test.mjs
```
