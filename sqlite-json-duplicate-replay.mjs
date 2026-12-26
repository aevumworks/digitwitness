// Synthetic native parser replay. Not a general JSON validator.
import { DatabaseSync } from 'node:sqlite';
import { pathToFileURL } from 'node:url';
import { auditHandoff } from './json-id-handoff.mjs';

const approved = '[{"key":"a","id":2}]';
const fixtures = [
  ['first-1-last-2', '[{"key":"a","id":1,"id":2}]'],
  ['first-2-last-1', '[{"key":"a","id":2,"id":1}]'],
  ['escaped-name', String.raw`[{"key":"a","i\u0064":1,"id":2}]`],
  ['nested-duplicate', '[{"key":"a","id":2,"meta":{"id":1,"id":2}}]'],
  ['distinct-object-scopes', '[{"key":"a","id":2,"meta":{"id":1}}]'],
  ['identical-duplicate', '[{"key":"a","id":2,"id":2}]'],
];
export function replay() {
  const db = new DatabaseSync(':memory:');
  try {
    const read = db.prepare(
      "select json_valid(?) as valid, json_extract(?, '$[0].id') as projected, json(?) as rendered"
    );
    const rows = fixtures.map(([name, raw]) => {
      const sql = read.get(raw, raw, raw);
      const js = JSON.parse(raw)[0].id;
      let strict;
      try {
        strict = auditHandoff(approved, raw, 'key', 'id').matched ? 'matched' : 'changed';
      } catch (e) {
        if (e.message !== 'duplicate JSON member name') throw e;
        strict = 'duplicate';
      }
      return { name, sqlite_json_valid: sql.valid, sqlite_id: sql.projected,
        js_id: js, sqlite_json_preserves_fixture_bytes: sql.rendered === raw,
        sqlite_matches_approved_id: sql.projected === 2, js_matches_approved_id: js === 2,
        strict_handoff: strict };
    });
    return { node: process.version, sqlite: db.prepare('select sqlite_version() as v').get().v, rows };
  } finally {
    db.close();
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  console.log(JSON.stringify(replay(), null, 2));
}
