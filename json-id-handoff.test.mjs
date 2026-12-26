import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { readFileSync, mkdtempSync, writeFileSync, rmSync, truncateSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { DatabaseSync } from 'node:sqlite';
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

test('optional NUL member guard protects SQLite path projection without changing default JSON identity', () => {
  const before = '[{"key":"a","id":2}]';
  const fixtures = [
    [String.raw`[{"key":"a","id\u0000legacy":1,"id":2}]`, 1, true],
    [String.raw`[{"key":"a","id":2,"id\u0000legacy":1}]`, 2, true],
    [String.raw`[{"key":"a","id2":1,"id":2}]`, 2, false],
    [String.raw`[{"key":"a","id":2,"note":"a\u0000b"}]`, 2, false],
    [String.raw`[{"key":"a","id":2,"meta":{"a\u0000b":1}}]`, 2, true],
  ];
  const db = new DatabaseSync(':memory:');
  try {
    const query = db.prepare("select json_valid(?) as valid, json_extract(?, '$[0].id') as id");
    for (const [raw, projected, reject] of fixtures) {
      const sql = query.get(raw, raw);
      assert.equal(sql.valid, 1);
      assert.equal(sql.id, projected);
      assert.equal(auditHandoff(before, raw, 'key', 'id').matched, true);
      const options = {rejectNulMemberNames: true};
      if (reject) {
        assert.throws(() => auditHandoff(before, raw, 'key', 'id', options), /NUL in JSON member name/);
        assert.throws(() => auditHandoff(raw, before, 'key', 'id', options), /NUL in JSON member name/);
      } else {
        assert.equal(auditHandoff(before, raw, 'key', 'id', options).matched, true);
      }
    }
  } finally { db.close(); }
});

test('optional NUL member name policy is applied in actual CLI', () => {
  const tmp = mkdtempSync(join(tmpdir(), 'digitwitness-nul-'));
  try {
    const before = join(tmp, 'before.json'), after = join(tmp, 'after.json');
    writeFileSync(before, '[{"key":"a","id":2}]');
    writeFileSync(after, String.raw`[{"key":"a","id\u0000legacy":1,"id":2}]`);
    const args = ['json-id-handoff.mjs', before, after, 'key', 'id'];
    const ordinary = spawnSync(process.execPath, args, {encoding:'utf8'});
    assert.equal(ordinary.status, 0, ordinary.stderr);
    assert.equal(JSON.parse(ordinary.stdout).matched, true);
    const guarded = spawnSync(process.execPath, [...args, '--reject-nul-member-names'], {encoding:'utf8'});
    assert.equal(guarded.status, 2, guarded.stderr);
    assert.match(guarded.stderr, /NUL in JSON member name/);
    assert.equal(guarded.stdout, '');
  } finally { rmSync(tmp, {recursive:true, force:true}); }
});


test('CLI refuses invalid UTF-8 before distinct source bytes can collapse to one row key', () => {
  const tmp = mkdtempSync(join(tmpdir(), 'digitwitness-utf8-'));
  try {
    const before = join(tmp, 'before.json'), after = join(tmp, 'after.json');
    const args = ['json-id-handoff.mjs', before, after, 'key', 'id'];
    const framed = byte => Buffer.concat([Buffer.from('[{"key":"A'), Buffer.from([byte]), Buffer.from('","id":2}]')]);
    const valid = '[{"key":"A\ufffd","id":2}]';
    const invalidA = framed(0xff), invalidB = framed(0xfe);
    const both = (a,b) => {
      writeFileSync(before,a); writeFileSync(after,b);
      return spawnSync(process.execPath,args,{encoding:'utf8'});
    };
    for (const [a,b] of [[invalidA,invalidB],[valid,invalidA],[invalidB,valid]]) {
      const r=both(a,b);
      assert.equal(r.status,2,r.stderr);
      assert.match(r.stderr,/invalid UTF-8/);
      assert.equal(r.stdout,'');
    }
    assert.equal(both(valid,valid).status,0); // a legitimate replacement character is data
    assert.equal(both('[{"key":"中文😀","id":2}]','[{"key":"中文😀","id":2}]').status,0);
    // Preserve the existing JSON parser's rejection of a leading BOM.
    assert.equal(both('\ufeff'+valid,valid).status,2);
    writeFileSync(before,valid);
    writeFileSync(after,'');
    truncateSync(after,16*1024*1024+1);
    const oversized=spawnSync(process.execPath,args,{encoding:'utf8'});
    assert.equal(oversized.status,2);
    assert.match(oversized.stderr,/input budget/);
    const directory=spawnSync(process.execPath,['json-id-handoff.mjs',before,tmp,'key','id'], {encoding:'utf8'});
    assert.equal(directory.status,2);
    assert.match(directory.stderr,/ordinary JSON file/);

  } finally { rmSync(tmp,{recursive:true,force:true}); }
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
