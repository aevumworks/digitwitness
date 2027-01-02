# Exact task assignment from a CSV, no solver installation

Download these two files into an empty folder:

- [assignment-csv.pyz](square-csv-demo/assignment-csv.pyz), 10,001 bytes, SHA-256 `113a4232efb4dcc70d982eea991d3b5c0f0d0eca66b112e42bcbfde084dce68d`
- [costs.csv](square-csv-demo/costs.csv), SHA-256 `fb48af268fbfab7fe4754b2132db9901561a1f6ae10e38eda3db342d9df71b73`

With Python 3.10+ (no third-party packages), run:

```sh
python -I -S assignment-csv.pyz solve costs.csv certificate.json --sha256 fb48af268fbfab7fe4754b2132db9901561a1f6ae10e38eda3db342d9df71b73
python -I -S assignment-csv.pyz export costs.csv certificate.json delivery.csv --sha256 fb48af268fbfab7fe4754b2132db9901561a1f6ae10e38eda3db342d9df71b73
python -I -S assignment-csv.pyz check costs.csv certificate.json delivery.csv --sha256 fb48af268fbfab7fe4754b2132db9901561a1f6ae10e38eda3db342d9df71b73
```

The sample allocates four tasks, exact total `4611686018427387963`, with Unicode, quoted commas and leading-zero identifiers preserved. The last command checks the independently pinned source, exact original objective certificate and delivered CSV row bindings. Correct CSV SHA-256 `a4d71e46bcd134f2f6d9463204991d3b0be31c7be02e060e8a85afdd557a6660`. See [example certificate](square-csv-demo/cert.json) and [example delivery](square-csv-demo/delivered.csv).

Create your own explicit complete square grid (header `task,worker1,worker2,...`; rows have a unique task ID followed by signed canonical integer costs). Up to 64 tasks and workers, all possible pairings, one-to-one, magnitudes below 2^63, UTF-8 optionally BOM. No fractional costs or missing entries. Unlike the [SciPy centering experiment](SQUARE-ASSIGNMENT-EXACT.md), this portable producer uses exact integer flow directly; it doesn't convert costs to float. It uses a complete original-cost residual certificate. The approved source digest must be independently retained. Use trusted CSV input and explicit text import when opening identifiers or large integers in a spreadsheet; spreadsheet auto-conversion can change data.

All writing uses new names only, exclusive hard links on a stable local filesystem; an existing file is never overwritten by these commands. Exit 0 accepted, 1 row mismatch on check, 2 malformed/unapproved evidence or refused delivery. Exact total is printed as a decimal string to avoid JavaScript number conversion. The tool does not dispatch work, assign real resources, or ascertain that source costs are correct. Source build: `python -S build_square_csv_kit.py square-csv-demo/assignment-csv.pyz`. Four tests include 40 exhaustive comparisons and nine isolated real CLI invocations (valid and intentionally wrong).
