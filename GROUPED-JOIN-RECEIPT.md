# A grouped join can preserve row count yet put the total on the wrong row

[Pandas issue #73401](https://github.com/pandas-dev/pandas/issues/73401)
reports a null-key aggregate joined to the wrong row through a MultiIndex.
We independently varied source order, group sorting and left-row order in
a synthetic integer example. The source totals are 7 for key ("x", 1) and
99 for (null, 1); key ("y", 1) has no aggregate. Every left row retains
an independent ID. No customer data is used.

Actual native results, 24 cases per version (2 source orders × 2 sort
settings × 6 left permutations):

| pandas | MultiIndex groupby + join | reset_index + left merge |
| --- | ---: | ---: |
| 2.2.3 | 24/24 cases differ | 24/24 match |
| 3.1.2 | 24/24 cases differ | 24/24 match |

Across both versions, the keyed sum receipt independently catches all
48 incorrect joins and accepts all 48 merge controls. The row count alone
does not detect the transferred value. This is bounded to the tested
fixture family; not a claim that every MultiIndex join is incorrect.
No upstream fix or submission is claimed.

The reader-only, dependency-free receipt compares left-row IDs and exact
integer grouped totals from separately approved source rows. The reviewed
contract explicitly states whether null-key groups exist and whether
nulls match. An absent group is distinct from a sum of zero. Source
and left IDs are unique, observation order is irrelevant; duplicate
or absent output rows are reported. This is not a general SQL engine;
keys are literal strings, integers or null, values integer, 1–4 key parts.

```sh
python -S -B group_join_receipt.py approved.json observed.json --plan-sha256 APPROVED_DIGEST
```

The plan:
```json
{"width":2,"include_null_groups":true,"match_nulls":true,
 "source":[{"id":"s1","key":[null,1],"value":99}],
 "left":[{"id":"a","key":[null,1]},{"id":"b","key":["y",1]}]}
```
Observed output:
```json
[{"id":"a","value":99},{"id":"b","value":null}]
```
Exit 0 matches, 1 differs, 2 invalid or unavailable. Do not derive the
approved plan from the delivered values. The receipt does not execute a producer
or repair source files; it independently calculates expected sums.

Native replay:
```sh
python -B grouped_join_replay.py
python -S -B -m unittest test_group_join_receipt -v
```
Frozen independent observations: [2.2.3](grouped-join-223-observed.json),
[3.1.2](grouped-join-312-observed.json).

## No-install preview of the actual captured outputs

```sh
python -S -B try_group_join.py
```

This uses exact pinned output rosters captured from both native pandas
versions, rather than rerunning either DataFrame engine. Ten CLI verdicts
include actual wrong join values, correct merge, reorder, missing row,
and incorrect approval pin. No dependency, no producer invocation,
no source changes. [Observed replay](grouped-join-trial-observed.json).
Generate native captures separately via `python -B grouped_join_replay.py
--capture` with the relevant installed version.

For unaggregated one-to-many joins, see [nullable left join row-pair identity](NULL-LEFT-JOIN-RECEIPT.md). It independently checks source ID pairs, including duplicate-key multiplicity and null-key matching.
