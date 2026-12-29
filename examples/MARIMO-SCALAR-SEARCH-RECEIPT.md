# The same visible table can return different search results

[marimo issue #12570](https://github.com/marimo-team/marimo/issues/12570)
reports that pandas object columns holding dates or decimals are skipped.
We exercised the actual marimo 0.26.1 table managers, Narwhals 2.31.0,
pandas 3.1.2 and Polars 2.2.0 using four fictional order rows. Eight
queries × four representations = 32 real table search calls.

Against a declared literal scalar-text search policy, the original
pandas table missed five expected query rosters. The same records
representation incorrectly matches two null-bearing rows for "none"
(one query discrepancy). Polars (UUID explicitly represented as text)
and a separately projected pandas display table each match all eight.
No UI, model, network request or private dataset is used.

## Admit an explicit display projection

```python
from scalar_table_search import display_scalar,select
from datetime import date
from decimal import Decimal
assert display_scalar(date(2024,1,5)) == "2024-01-05"
assert display_scalar(Decimal("19.990")) == "19.990"
assert display_scalar(["not searchable"]) is None
```

The helper supports exact ordinary strings, bounded Python integers,
booleans, dates, finite Decimals and UUIDs. It does not call arbitrary
objects' string methods, treat null as "None"/"nan", silently expand
containers, infer all pandas object types, or handle arbitrary
date-time/timezone/float semantics. Return `None` means unavailable to
this selected display search, not a real string or an assertion that
the source was null. Use a separate display projection and preserve
source values and row identities for actual data operations.

The receipt compares a literal case-folded substring query against
independently approved display cells. This is not a replacement for
regex, a generic SQL query or all UI search behavior.

```sh
python -S -B scalar_table_search.py plan.json observed.json --plan-sha256 APPROVED_SHA256
```

Plan: `{"query":"2024","columns":["order_date"],"rows":[{"id":"r1","display":["2024-01-05"]}]}`.
Observed is a JSON array of ordered row IDs. Exit 0 matches, 1 differs,
2 invalid/unavailable. Counts and mismatch positions are reported,
not source values. No files are changed.

Native replay: install marimo 0.26.1, Narwhals 2.31.0, pandas 3.1.2,
Polars 2.2.0 and NumPy 2.6.0, then run
`python -B -m examples.marimo_scalar_search_replay`.
The reporter has a proposed fix; no duplicate upstream submission.
