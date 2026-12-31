# A Boolean slice can produce a mode despite insufficient valid observations

[Arrow #56500](https://github.com/apache/arrow/issues/56500) describes
a sliced Boolean array whose mode admission depends on whether its null
count was previously computed. Counting valid observations rather than
array slots is essential for minimum-support rules.

We enumerated all 81 length-four Boolean/null sources, six nonempty
proper slices, two mode counts, three explicit min_count values around
the actual valid count, both null policies, and four physical
representations. Per version (PyArrow 25.0.1 and 27.0.0), 23,328 native
mode calls were compared against independent literal Boolean counts.
Every error is in the cold Boolean slice with skip_nulls=true:
828 / 2,916 calls admit a result that should be empty. The other seven
groups (20,412 calls) are exact, including a warmed null count,
a separately materialized Boolean slice, integer representation and
strict null policy. Across both versions: 46,656 calls, 1,656 incorrect
admissions. These finite synthetic controls do not estimate incidence.

The standard-library receipt checks an independently approved Boolean/null
source, exact slice, min_count, n and skip_nulls policy. It calculates
validity, mode counts and ascending Boolean tie order separately.
```sh
python -B boolean_mode_replay.py
python -S -B -m unittest test_boolean_mode_receipt -v
```
The first command requires PyArrow; the second rechecks pinned native
evidence without native dependencies.

Example approved plan:
```json
{"source":[null,true,null,false],"offset":1,"length":2,"n":1,"skip_nulls":true,"min_count":2}
```
The correct observed array is `[]`, not `[{"mode":true,"count":1}]`.
```sh
python -S -B boolean_mode_receipt.py plan.json observed.json --plan-sha256 APPROVED_SHA256
```
Exit 0 matches, 1 discrepancy, 2 invalid/unavailable evidence. This is
an acceptance check, not a production patch or a general categorical-mode
implementation.
