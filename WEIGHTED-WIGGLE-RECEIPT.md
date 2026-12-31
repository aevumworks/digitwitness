# A streamgraph can preserve every layer thickness and still shift every boundary

[Matplotlib #32879](https://github.com/matplotlib/matplotlib/issues/32879)
reports that integer and float inputs to weighted-wiggle streamgraphs
can produce different shapes. Comparing only layer thickness, total mass
or the source numbers cannot catch a displaced baseline.

This receipt evaluates a deliberately explicit weighted-wiggle contract.
The column's initial center is zero. At each later column the center shift
is the sum of each layer change weighted by its upper midpoint relative
to the column center, with zero weight ratio when the total is zero.
Absolute lower and upper bands are computed with exact rational
arithmetic from independently approved small nonnegative integers.
The observed boundary tokens are canonical finite binary64 hex values.
The receipt compares absolute bands and thickness separately, checks
column/layer identity and rejects missing, extra, duplicate and inverted
bands. This implements the stated weighting convention, not a universal
definition of a streamgraph.

## Actual native comparison

Each version of Matplotlib (3.10.8 and 3.11.2) rendered 29 original
synthetic data sets with five representations: Python integer lists,
int32, int64, float64 and explicit fill_between of the rational baseline.
All three integer representations differ in 26/29 charts (588 incorrect
boundary coordinates each). All 29 float and explicit charts match in
each version. **Every observed layer thickness is correct** across all
290 chart constructions in both versions. The selected inputs include
zero-mass columns and constant controls. This does not estimate real-world
incidence.

Run with the numerical packages:
```sh
python -B weighted_wiggle_replay.py
```
Or review the frozen real observations without Matplotlib:
```sh
python -S -B -m unittest test_weighted_wiggle_receipt -v
```

## Apply to a new report

The approved plan contains ordered column IDs and ordered layer values:
```json
{"columns":["0","1"],"layers":[{"id":"A","values":[2,4]},{"id":"B","values":[2,2]}],"absolute_tolerance":"0.000000001"}
```
Each observed band identifies its layer and column and supplies
`lower_hex` and `upper_hex` as finite binary64 hex strings (Python
`float.hex()`). The receipt returns changed bands and wrong thickness bands
separately. Provide the independently approved plan's SHA-256:
```sh
python -S -B weighted_wiggle_receipt.py plan.json observed.json --plan-sha256 APPROVED_SHA256
```
Exit 0 exact within approved tolerance, 1 discrepancy, 2 invalid evidence.
The receipt does not inspect a PNG or infer a contract from observed polygons.

## Unsigned data needs two numerical controls, not just one

A separate native experiment uses 18 small nonnegative streams represented
as uint8, uint32 and uint64. In addition to the actual native integer and
float64 streamgraphs, a local algebraic reconstruction varies the fractional
reciprocal and signed layer-change calculation independently and supplies
the resulting bands to native fill_between. It does not patch Matplotlib.

| Path | Wrong charts / 54 per version |
| --- | ---: |
| Native unsigned stackplot | 48 |
| Local fractional reciprocal only | 45 |
| Local signed changes only | 45 |
| Local both factors | 0 |
| Native float64 on the same small integer values | 0 |

Each Matplotlib version constructs 270 charts; 540 total across versions.
The uint64 native path also loses layer thickness in 14/18 charts, because
a wrapped negative change can produce a huge displaced baseline at which
small increments cannot be represented. The fractional-reciprocal-only
control still loses thickness in 14/18 uint64 charts. Correcting both
factors or accepting exactly representable small integer input as float64
produces the independently approved bands in this experiment.

This is a deliberately bounded input policy. Do not blindly cast arbitrary
large uint64 values into float64 or claim a universal correction. The two
controls show why a reciprocal-only change does not address the full
unsigned-input case.

```sh
python -B weighted_wiggle_unsigned_replay.py
python -S -B -m unittest test_weighted_wiggle_unsigned_replay -v
```

The native [3.10.8](weighted-wiggle-unsigned-3108-observed.json) and
[3.11.2](weighted-wiggle-unsigned-3112-observed.json) reports are pinned.
