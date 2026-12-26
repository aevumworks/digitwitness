import test from 'node:test';
import assert from 'node:assert/strict';
import { replay } from './sqlite-json-duplicate-replay.mjs';

test('native JSON validity and selected value are not unique member identity', () => {
  const r = replay();
  // These assert the observed native behavior, not a promise for all versions.
  assert.equal(r.rows.length, 6);
  assert.ok(r.rows.every(row => row.sqlite_json_valid === 1));
  assert.deepEqual(r.rows.map(row => row.sqlite_id), [1, 2, 1, 2, 2, 2]);
  assert.deepEqual(r.rows.map(row => row.js_id), [2, 1, 2, 2, 2, 2]);
  assert.ok(r.rows.every(row => row.sqlite_json_preserves_fixture_bytes));
  assert.deepEqual(r.rows.map(row => row.strict_handoff),
    ['duplicate', 'duplicate', 'duplicate', 'duplicate', 'matched', 'duplicate']);
  assert.equal(r.rows.filter(row => row.sqlite_matches_approved_id !== row.js_matches_approved_id).length, 3);
});
