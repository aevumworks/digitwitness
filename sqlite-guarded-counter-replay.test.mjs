import {test} from 'node:test';
import assert from 'node:assert/strict';
import {replay} from './sqlite-guarded-counter-replay.mjs';

test('actual guarded counter agrees with exact BigInt for both table modes and invalid bindings',()=>{
  const report=replay();
  assert.deepEqual([report.cases,report.accepted,report.rejected,report.other_controls],[162,122,40,11]);
});
