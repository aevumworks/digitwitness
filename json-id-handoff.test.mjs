import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { auditHandoff } from './json-id-handoff.mjs';

const source = '[{"key":"a","id":9007199254740993},{"key":"b","id":9007199254740992}]';
const audit = after => auditHandoff(source, after, 'key', 'id');

test('exact numeric source tokens and string IDs compare across row reordering', () => {
  const r = audit('[{"key":"b","id":"9007199254740992"},{"key":"a","id":"9007199254740993"}]');
  assert.equal(r.matched, true);
});
test('equal ID set and count cannot hide reassociation', () => {
  const r = audit('[{"key":"a","id":9007199254740992},{"key":"b","id":9007199254740993}]');
  assert.deepEqual(r.changed_id_positions, [{before:0,after:0},{before:1,after:1}]);
  assert.equal(r.matched, false);
});
test('missing and new rows are independent', () => {
  const r = audit('[{"key":"c","id":9007199254740993},{"key":"b","id":9007199254740992}]');
  assert.deepEqual(r.missing_reference_indices,[0]);
  assert.deepEqual(r.added_delivery_indices,[0]);
  assert.equal(r.matched,false);
  assert.equal(audit('[]').matched,false);
});
test('invalid or ambiguous inputs fail closed', () => {
  for (const raw of ['{}','[{"key":"a","id":1},{"key":"a","id":2}]',
    '[{"key":"a","id":1e2}]','[{"key":"a","id":"001"}]','[{"key":1,"id":1}]',
    '[{"key":"a","id":null}]','[{"key":"a"}]']) assert.throws(() => audit(raw));
  assert.throws(() => auditHandoff('[]','[]','key','id'));
});
const jq = spawnSync('jq',['--version'],{encoding:'utf8',timeout:5000});
test('actual jq arithmetic and dedup: source-relative acceptance', {skip: jq.status !== 0 || !/^jq-1\.[78](?:\.|$)/.test(jq.stdout.trim())}, () => {
  const before = readFileSync(new URL('./examples/sqlite-numeric-ids.json',import.meta.url),'utf8');
  function compare(filter) {
    const run = spawnSync('jq',['-ce',filter],{input:before,encoding:'utf8',timeout:5000});
    assert.equal(run.status,0,run.stderr);
    return auditHandoff(before,run.stdout,'label','id');
  }
  // Existing literal precision support varies by jq build. Explicit
  // text-first conversion from intact input is the tested positive case
  // on this runtime; other builds are reported by the standalone replay.
  const exact = compare('.');
  const text = compare('map(.id |= tostring) | unique_by(.id)');
  if (exact.matched) assert.equal(text.matched,true);
  const addedZero = compare('map(.id |= .+0)');
  assert.equal(addedZero.matched,false);
  const dedup = compare('map(.id |= .+0) | unique_by(.id)');
  assert.equal(dedup.matched,false);
  assert.ok(dedup.missing_reference_indices.length > 0);
});
