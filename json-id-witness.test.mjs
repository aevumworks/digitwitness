import test from 'node:test';
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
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
