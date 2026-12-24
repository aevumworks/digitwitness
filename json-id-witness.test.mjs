import test from 'node:test';
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { auditIds } from './json-id-witness.mjs';

test('SQLite integer primary keys preserved at JSON export but not Number import', () => {
  const db = new DatabaseSync(':memory:');
  try {
    db.exec('CREATE TABLE items(id INTEGER PRIMARY KEY, label TEXT)');
    const insert = db.prepare('INSERT INTO items VALUES (?, ?)');
    for (const [id, label] of [[42n,'a'],[9007199254740992n,'b'],[9007199254740993n,'c'],
      [9223372036854775806n,'d'],[9223372036854775807n,'e']]) insert.run(id, label);
    const numeric = db.prepare("SELECT json_group_array(json_object('id',id,'label',label)) AS json FROM (SELECT id,label FROM items ORDER BY id)").get().json;
    const control = db.prepare("SELECT json_group_array(json_object('id',CAST(id AS TEXT),'label',label)) AS json FROM (SELECT id,label FROM items ORDER BY id)").get().json;
    assert.equal(db.prepare('SELECT count(*) AS n FROM items').get().n, 5);
    assert.equal(new Map(JSON.parse(numeric).map(row => [row.id, row.label])).size, 3);
    assert.equal(new Map(JSON.parse(control).map(row => [row.id, row.label])).size, 5);
    assert.deepEqual(auditIds(numeric,'id'), { rows:5, exact_distinct_integer_ids:5,
      number_distinct_keys:3, source_duplicate_rows:0, distinct_id_loss:2, collision_row_indices:[[1,2],[3,4]] });
  } finally { db.close(); }
});

test('source duplicates and exact integer collisions are separate', () => {
  assert.deepEqual(auditIds('[{"id":1},{"id":1},{"id":2}]','id'), {
    rows:3, exact_distinct_integer_ids:2, number_distinct_keys:2,
    source_duplicate_rows:1, distinct_id_loss:0, collision_row_indices:[],
  });
});

test('signed zero denotes the same mathematical integer', () => {
  const r = auditIds('[{"id":-0},{"id":0}]','id');
  assert.equal(r.exact_distinct_integer_ids, 1);
  assert.equal(r.distinct_id_loss, 0);
});

test('refuse missing, string, nested, noninteger or exponent IDs', () => {
  for (const s of ['[{}]','[{"id":"2"}]','[{"x":{"id":2}}]','[{"id":2.5}]',
    '[{"id":1e3}]','{"id":2}','[null]']) assert.throws(() => auditIds(s,'id'));
});

test('strict identity detects non-colliding rounded IDs from SQLite', () => {
  const db = new DatabaseSync(':memory:');
  const dir = mkdtempSync(join(tmpdir(), 'digitwitness-'));
  try {
    db.exec('CREATE TABLE t(id INTEGER PRIMARY KEY); INSERT INTO t VALUES (42),(9007199254740993),(9223372036854775807)');
    const raw = db.prepare("SELECT json_group_array(json_object('id',id)) AS raw FROM (SELECT id FROM t ORDER BY id)").get().raw;
    const exact = db.prepare("SELECT json_group_array(json_object('id',CAST(id AS TEXT))) AS raw FROM (SELECT id FROM t ORDER BY id)").get().raw;
    assert.equal(new Set(JSON.parse(raw).map(r=>r.id)).size,3);
    const reference = new Set(JSON.parse(exact).map(r=>r.id));
    assert.equal(JSON.parse(raw).filter(r=>reference.has(BigInt(r.id).toString())).length,1);
    assert.equal(auditIds(raw,'id').distinct_id_loss,0);
    assert.deepEqual(auditIds(raw,'id',{requireExactIds:true}).changed_integer_row_indices,[1,2]);
    const file = join(dir,'ids.json');
    writeFileSync(file,raw);
    const cli = fileURLToPath(new URL('./json-id-witness.mjs',import.meta.url));
    const run = (...flags) => spawnSync(process.execPath,[cli,file,'id',...flags],{encoding:'utf8'});
    assert.equal(run().status,0);
    const strict = run('--require-exact-ids');
    assert.equal(strict.status,1);
    assert.deepEqual(JSON.parse(strict.stdout).changed_integer_row_indices,[1,2]);
    writeFileSync(file,'[{"id":-0},{"id":9007199254740992},{"id":-9007199254740994}]');
    assert.equal(run('--require-exact-ids').status,0);
    assert.equal(run('--unknown').status,2);
  } finally { db.close(); rmSync(dir,{recursive:true,force:true}); }
});
