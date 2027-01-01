# Timed recurring calendar occurrence identity

A calendar occurrence may be moved to another day or overlap another
occurrence while keeping its original recurrence identity.
[RFC 5545 section 3.8.4.4](https://www.rfc-editor.org/rfc/rfc5545.html#section-3.8.4.4)
defines RECURRENCE-ID by the original recurrence slot, not the new
scheduled start. Deduplicating on current start time, or merely UID,
can therefore remove valid occurrences. Local recurring time also
changes UTC offset at a daylight-saving transition.

This checker compares two explicit, expanded, timed occurrence JSON
rosters. Each entry contains exactly `uid`, `recurrence_id`, `start`,
and `end`, all timestamps with explicit known offsets. The fixed
snapshot key is exact UID plus the original recurrence instant;
start/end are compared as separate normalized UTC instants.
Duplicate occurrence identities are unavailable rather than
silently collapsed. A different offset that describes the same
instant matches. Floating dates, all-day values, unknown offsets,
unexpanded RRULEs, revisions/SEQUENCE, cancellations and timezone
definition validity are not covered. Supply the approved expanded
snapshot independently; do not manufacture it from the candidate.

```sh
python -S -B occurrence_receipt.py approved.json expanded.json --require-approved-sha256 APPROVED_SHA256
```

Exit 0 match, 1 missing/extra/re-timed occurrence, 2 unavailable.
The tool reads only the two named local JSON files (2 MiB each).
Results include affected UID/recurrence identities, not event titles
or attendee information. It does not import, edit, schedule or send
calendar entries.

## Native local evaluation

Four invented ICS calendars were expanded with actual icalendar
7.3.3 and recurring-ical-events 3.10.3, including a moved event that
coincides with another recurring event, a removed occurrence (EXDATE),
a moved event **without** overlap, and two independent events with
identical start times. All four native expanded sets match the
hand-authored expected roster.

Four deliberately incorrect downstream adapters were compared to
each native output: deduplicate by current start, deduplicate by UID,
replace original identity with scheduled start, and keep the wrong
fixed UTC offset across DST. Each adapter fails three of four cases.
The moved-without-overlap rekey and incorrect DST offset can return
exactly the right number of rows while failing identity or time.
The [native capture](occurrence-observed.json) records 20 real CLI
decisions, including eight exact matches and 12 mismatches.
These are deliberately constructed downstream transformations,
**not** bugs in the tested calendar libraries or a claim of a specific
Nextcloud server failure. No actual calendar/account or invitation
was touched.

```sh
python -m pip install icalendar==7.3.3 recurring-ical-events==3.10.3 python-dateutil==4.0.0
python -B occurrence_native_replay.py
python -S -B -m unittest test_occurrence_receipt
```
