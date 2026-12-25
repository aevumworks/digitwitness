import test from 'node:test';
import assert from 'node:assert/strict';
import { replay } from './sqlite-json-scalar-replay.mjs';

test('SQLite JSON integer token kind does not establish exact SQL integer identity',()=>{
  const r=replay();
  assert.equal(r.rows.length,9);
  assert.ok(r.rows.every(x=>x.json_kind==='integer' && x.expected===x.token));
  assert.deepEqual(r.rows.map(x=>x.sql_kind),['integer','integer','integer','integer','real','real','real','integer','real']);
  assert.deepEqual(r.scalar_changed,[5,6,8]);
  assert.deepEqual(r.scalar_collision_row_indices,[[4,5],[7,8]]);
  assert.equal(r.counts.rows,9);assert.equal(r.counts.scalar_distinct,7);assert.equal(r.counts.token_distinct,9);
  // 2^63 itself is exactly representable as REAL, unlike its successor.
  assert.equal(r.rows[4].exact_scalar,true);assert.equal(r.rows[5].exact_scalar,false);
});
