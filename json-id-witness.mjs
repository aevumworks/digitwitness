// Detect collisions caused by coercing exact JSON integer identifiers to Number.
// This is an offline, count/index diagnostic for a top-level array of records.
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

export function auditIds(text, field, { requireExactIds = false } = {}) {
  if (typeof field !== 'string' || !field) throw new Error('nonempty identifier field required');
  const token = Symbol('source integer');
  const rows = JSON.parse(text, (key, value, context) => {
    if (key !== field || typeof value !== 'number') return value;
    if (!context || typeof context.source !== 'string') throw new Error('JSON source context unavailable');
    return { [token]: context.source, value };
  });
  if (!Array.isArray(rows)) throw new Error('expected a top-level array');
  const exact = new Set();
  const groups = new Map();
  const changedRows = [];
  rows.forEach((row, index) => {
    if (!row || typeof row !== 'object' || Array.isArray(row) ||
        !Object.hasOwn(row, field) || !row[field] ||
        !/^-?(0|[1-9][0-9]*)$/.test(row[field][token] ?? '') ||
        !Number.isFinite(row[field].value)) {
      throw new Error('every row must have a finite plain integer JSON token in the selected field');
    }
    const { value, [token]: raw } = row[field];
    const id = BigInt(raw).toString();
    if (requireExactIds && BigInt(value) !== BigInt(raw)) changedRows.push(index);
    exact.add(id);
    if (!groups.has(value)) groups.set(value, { ids: new Set(), rows: [] });
    const group = groups.get(value);
    group.ids.add(id);
    group.rows.push(index);
  });
  return {
    rows: rows.length,
    exact_distinct_integer_ids: exact.size,
    number_distinct_keys: groups.size,
    source_duplicate_rows: rows.length - exact.size,
    distinct_id_loss: exact.size - groups.size,
    collision_row_indices: [...groups.values()].filter(g => g.ids.size > 1).map(g => g.rows),
    ...(requireExactIds ? { changed_integer_row_indices: changedRows } : {}),
  };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const strict = process.argv.length === 5 && process.argv[4] === '--require-exact-ids';
    if (process.argv.length !== 4 && !strict) throw new Error('usage: node json-id-witness.mjs FILE FIELD [--require-exact-ids]');
    const result = auditIds(readFileSync(process.argv[2], 'utf8'), process.argv[3], {requireExactIds: strict});
    console.log(JSON.stringify(result, null, 2));
    process.exitCode = result.distinct_id_loss || result.changed_integer_row_indices?.length ? 1 : 0;
  } catch (error) {
    console.error('Could not audit numeric identifiers:', error.message);
    process.exitCode = 2;
  }
}
