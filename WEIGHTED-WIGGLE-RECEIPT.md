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
