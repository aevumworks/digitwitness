import { test } from 'node:test';
import assert from 'node:assert/strict';
import { witness } from './timestamp-delta-witness.mjs';

test('one nanosecond at a real-example scale collapses after coercion', () => {
  const a=1544712660000000000n;
  const r=witness([String(a),String(a+1n),String(a+2n)]);
  assert.equal(r.exactIntegerTimestamps,1);
  assert.deepEqual(r.changedTimestampPositions,[2,3]);
  assert.equal(r.distinctNumberTimestamps,1);
  assert.equal(r.newCollisionGroups,1);
  assert.equal(r.changedIntervals,2);
  assert.equal(r.collapsedNonzeroIntervals,2);
});

test('duplicates and reverse time are distinguished from new collisions', () => {
  const r=witness(['3','3','1','0']);
  assert.equal(r.newCollisionGroups,0);
  assert.equal(r.changedIntervals,0);
  assert.equal(r.collapsedNonzeroIntervals,0);
  assert.equal(r.distinctNumberTimestamps,3);
});

test('detect subtraction rounding even if endpoint integers are exact', () => {
  const r=witness(['1','18446744073709549568']);
  assert.equal(r.exactIntegerTimestamps,2);
  assert.equal(r.changedIntervals,1);
});

test('reject numbers, noncanonical strings and out-of-range integers', () => {
  for(const v of [[],[1],['01'],['-1'],['18446744073709551616'],['1e2']])
    assert.throws(()=>witness(v));
  assert.equal(witness(['18446744073709551615']).changedTimestampPositions.length,1);
});
