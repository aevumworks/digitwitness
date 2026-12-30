# A pandas day-offset upgrade changes the intended next instant

The [pandas 3.0 release notes](https://pandas.pydata.org/pandas-docs/version/3.0/whatsnew/v3.0.0.html)
document a change to `offsets.Day` across daylight-saving transitions.
The calendar-day and elapsed-24-hour policies are distinct; neither is
universally correct for billing, scheduled jobs or reporting boundaries.
Even a consistent elapsed-duration check cannot prove that both event
instants were retained.

Use a separately approved pair of explicit-offset timestamps per stable
step ID, with CSV header `id,start,end`:

```csv
id,start,end
next,2025-03-09T00:00:00-05:00,2025-03-10T00:00:00-04:00
```

Compare the observed source and destination timestamps without pandas:

```sh
python -S -B calendar_step_receipt.py approved.csv observed.csv --require-approved-sha256 APPROVED_HASH
```

It compares both normalized UTC instants, reports missing/unexpected
IDs, changed start, changed end and elapsed-duration differences.
An equal elapsed duration with both instants shifted is still rejected.
Supports unique IDs and explicit offsets at microsecond precision, up to
50,000 steps and 8 MiB per input. No local timezone inference, calendar
calculation, timestamp repair or output changes. Exit 0 same approved
instants, 1 discrepancy, 2 unavailable/unsupported.

## Actual version replay

The fictional controls use explicitly chosen midnight pairs for spring
and fall in New York, Berlin and Lord Howe, plus an ordinary day. Each
case has two independent approvals: the stated next local midnight
(using literal offsets), and exactly 24 hours later in UTC. Seven inputs
times five native operations yield 35 observations per version.

| Operation | pandas 2.2.3 calendar matches | pandas 3.1.2 calendar matches |
| --- | ---: | ---: |
| offsets.Day(1) | 1/7 | 7/7 |
| DateOffset(days=1) | 7/7 | 7/7 |
| Timedelta(hours=24) | 1/7 | 1/7 |
| offsets.Hour(24) | 1/7 | 1/7 |
| date_range(freq="D") | 7/7 | 7/7 |

For example New York's 2025 fall-transition midnight plus `Day(1)`
produces 23:00 on the same calendar date in 2.2.3 and the next local
midnight in 3.1.2. Lord Howe controls include half-hour differences in
elapsed duration. The native change agrees with the documented policy;
this is migration evidence, not a fresh bug report.

```sh
python -m pip install pandas==2.2.3 numpy==2.3.5 tzdata==2026.6
python -B calendar_step_replay.py
python -S -B -m unittest test_calendar_step_receipt
```

Repeat with pandas 3.1.2. The [older observations](calendar-step-223-observed.json)
and [newer observations](calendar-step-312-observed.json) preserve actual
native timestamps and both policy verdicts, with exact replay in CI.
