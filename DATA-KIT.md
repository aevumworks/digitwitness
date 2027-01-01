# Select a receipt and run it from one local file

DigitWitness's full repository is a collection of independent experiments,
with optional dependencies for native replays. For everyday data handoffs
a small standard-library portable kit now packages eight useful entry
points and their exact dependencies. It is a source build, not a new
PyPI release or registry publication.

### See what it catches in one command

From a trusted source checkout with Python 3.10+:

```sh
python -S -B try_data_kit.py
```

The trial builds a temporary portable kit and runs 41 real invocations.
It checks two pinned native Pydantic 2.14.4 JSON captures (two hours
correctly delivered as 7,200,000 ms versus incorrectly as 7.2 ms),
then demonstrates the correct and swapped identities of two fictional CSV
orders and rejects an incorrect source digest. It also checks a pinned actual pandas
short-row loss capture and emits a rectangular CSV preserving literal cells.
It also replays 32 captured fixed-width byte-column evaluations from pandas 2.2.3 and 3.1.2: eight omitted columns are rejected, and 24 explicit or discovered columns match; no pandas installation. The original captured JSON
tokens are used as delivered; the native producer is not rerun. Temporary
files are removed, and every invocation checks that no input changed.

### Use it on your own approved inputs

Build the standalone file:

```sh
python -I -S build_data_kit.py --out digitwitness-data-kit.pyz
python -I -S digitwitness-data-kit.pyz --help
python -I -S digitwitness-data-kit.pyz bins --help
```

| Command | Purpose |
| --- | --- |
| `bins` | Assign exact equal-width binary64 bins or verify ordered labels |
| `duration` | Verify exact duration units and source row identity |
| `decimal-round` | Check fixed-scale decimal rounding |
| `ordered-table` | Check scalar table fields, values and row order |
| `csv-join-pairs` | Produce declared left/right identity pairs from two pinned CSV files |
| `csv-join-review` | Independently review an observed CSV join's pairs |
| `hierarchical-csv` | Verify multi-header CSV cell identity or emit a padded copy |
| `fixed-byte` | Check physical byte width and exact recorded row identities ([guide](FIXED-BYTE-ROSTER.md)); JSON evidence, not direct Parquet decoding |

Each subcommand keeps the original source module's documented arguments,
validation, and exit codes. The fixed dispatcher does not run arbitrary
modules or external commands. The exact source plan/digest and supporting
documentation remain the user's responsibility. The full repository
retains other tools, native research replays and separate guides.

## Acceptance

The builder writes 13 fixed ZIP members (ordinary source files, license,
entrypoint) with fixed timestamps/modes and no compression. It refuses
an existing output path and prints the SHA-256. Git attributes pin
the embedded source bytes so checkout line-ending settings do not change
the application from the same committed inputs.

```sh
python -S -B -m unittest test_data_kit
```

The test builds a real portable file, exercises all eight commands in a
separate temporary folder, and compares 24 actual invocation pairs to
the corresponding direct source commands, including incorrect deliveries
and invalid pins. It also verifies the builder's exclusive output path.
No third-party runtime packages, model calls, user data, or network
services are needed. This does not authenticate or sign the kit, and
does not imply that the entire research repository is installed.
