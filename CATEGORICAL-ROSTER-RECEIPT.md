# A missing category is not a measured zero

Monthly reports sometimes require a complete region × period roster even
when no transactions exist for a particular group. A correctly measured
zero can be equally important. The intended report should state which
rows are unobserved, not let a package default invent a value or omit a
required group.

Pandas documents that the default `observed` parameter for categorical
[groupby](https://pandas.pydata.org/pandas-docs/stable/generated/pandas.DataFrame.groupby.html)
changed to true in version 3.0. Our native comparison additionally examines
integer sums with `min_count=1` and exact category rosters.

## Try without setup

From the extracted development source, run:

```sh
python -S -B try_categorical_roster.py
```

Five actual local CLI calls check a complete report, missing unobserved groups, fabricated zero sums, an all-null group, and a mismatched approved-plan digest. Every input is fictional; no pandas or network is needed.

## Verify your explicit report

Use Python 3.10+ with no package installation, an independently approved
source CSV, and a JSON plan such as:

```json
{"keys":["region","period"],"amount":"amount","domains":[["North","South"],["Jan","Feb","Mar"]]}
```

The plan defines the full Cartesian roster, not merely keys present in
the transaction table. Each delivered group has columns `region,period,row_count,value_count,amount_sum`
(in precisely that order for this plan). `\N` explicitly represents a
missing sum or source amount. When there are no non-null amount values,
including groups with zero rows, the expected sum is `\N`. A genuine
sum of zero with at least one recorded amount is `0`. This is an explicit
report contract, not a universal rule for every business report.

```sh
python -S -B categorical_roster_receipt.py source.csv summary.csv plan.json --require-source-sha256 SOURCE_SHA256 --require-plan-sha256 PLAN_SHA256
```

Exit 0 means exact match, 1 lists missing roster ordinals, changed fields
or unexpected groups, and 2 indicates unavailable evidence (including
source keys outside the approved roster). The report never modifies inputs;
roster ordinals are zero-based in the order of the declared domain product.
The input and plan are pinned separately. Amounts are exact canonical
integers, not binary floating point; roster size is bounded at 10,000.
This checker does not infer missing categories or judge financial policy.

## Actual pandas reproduction

Python 3.12, NumPy 2.3.5, pandas 2.2.3 and 3.1.2. Two independent category
products (2 × 3 and 3 × 4), three fact tables each (recorded cancellation to
zero, real zero plus missing amounts, completely empty). We compared
native `groupby` default, `observed=True`, `observed=False`, and observed
aggregation then explicit reindexing; every sum used `min_count=1`.

| Method | pandas 2.2.3 exact reports | pandas 3.1.2 exact reports |
| --- | ---: | ---: |
| Default | 0/6 (46 unobserved groups have zero sum) | 0/6 (46 missing groups) |
| Explicit observed | 0/6 (46 missing groups) | 0/6 (46 missing groups) |
| Explicit full category product | 0/6 (46 unobserved groups have zero sum) | 6/6 |
| Observed aggregation + explicit roster | 6/6 | 6/6 |

The last method preserves the distinction across the tested versions;
only the counts are reindexed with `fill_value=0`, leaving unavailable
amounts missing. Neither version is accused of a new upstream bug; this
is a report-specific acceptance requirement with documented default
change. Use the native producer experiment to reproduce the distinction:

```sh
python -m pip install numpy==2.3.5 pandas==2.2.3
python -B categorical_roster_replay.py
python -B -m unittest test_categorical_roster_receipt categorical_roster_native_checks
```

Repeat with pandas 3.1.2 in a separate environment. Native CI uses both
pinned versions and the checked-in observation files, with no network
requests during the test and no user records.
