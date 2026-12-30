"""Independently review bundled, pinned native window captures without pandas."""
import argparse
from collections import Counter
import json
from pathlib import Path
from ns_window_receipt import expected_rows, load, review

ROOT = Path(__file__).resolve().parent
CAPTURES = {
    '2.2.3': ('ns-window-223-observed.json', '2bb6735a5e03597f08ad21784ec8147488ffebf7aabc701ea2fd9ac27a7af8c4'),
    '3.1.2': ('ns-window-312-observed.json', '9a2f15c8337420ea2e21c2e19bd7cc33c9b796811d3463559a00d851c8be1533'),
}

def classify(report):
    rows = {}
    for c in report['cases']:
        key = (c['case'], c['offset'], c['closed'])
        if key in rows:
            raise ValueError('duplicate captured case')
        ticks = report['index_ns'][c['case']]
        plan = {'index_ns': ticks, 'boundary_ns': c['expected_nudge_free_boundary'],
                'direction': 1 if int(ticks[-1]) >= int(ticks[0]) else -1,
                'closed': c['closed']}
        expected = expected_rows(plan)
        if c['expected'] != expected:
            raise ValueError('captured oracle differs from independent receipt')
        result = {'case': list(key), 'expected': expected}
        # Error is not an observed empty row list.
        if c['stage'] == 'comparison':
            r = review(plan, c['got'])
            result.update(outcome='exact' if r['matches'] else 'different',
                          observed=r['observed'], missing=r['missing'],
                          unexpected=r['unexpected'])
        elif c['stage'] == 'window_bounds':
            result.update(outcome='earlier_offset_error' if c['loop_offset_error_rows']
                          else 'bounds_error', error=c['error'],
                          earlier_error_rows=c['loop_offset_error_rows'])
        else:
            raise ValueError('unsupported captured stage')
        rows[key] = result
    return rows

def compare(root=ROOT):
    reports = {}
    for version, (name, pin) in CAPTURES.items():
        data = load(root / name, pin)
        if data['pandas'] != version:
            raise ValueError('capture version does not match')
        reports[version] = classify(data)
    a, b = reports.values()
    if a.keys() != b.keys():
        raise ValueError('captured case rosters differ')
    changes = []
    for key in sorted(a):
        if a[key]['expected'] != b[key]['expected']:
            raise ValueError('approved membership differs between versions')
        if a[key] != b[key]:
            changes.append({'case': list(key), 'before': a[key], 'after': b[key]})
    return {'scope': 'pinned_bundled_observations_not_fresh_pandas_execution',
            'cases_per_version': len(a),
            'counts': {v: dict(Counter(x['outcome'] for x in r.values()))
                       for v, r in reports.items()},
            'changed_cases': changes}

def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(compare(), indent=2, sort_keys=True))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
