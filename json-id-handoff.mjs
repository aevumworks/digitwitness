// Compare exact integer identity across two local JSON record arrays.
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const INTEGER = /^-?(0|[1-9][0-9]*)$/;
const MAX_BYTES = 16 * 1024 * 1024;

function indexRows(text, key, field) {
  if (typeof text !== 'string' || Buffer.byteLength(text) > MAX_BYTES) throw new Error('JSON exceeds input budget');
  const token = Symbol('numeric token');
  const rows = JSON.parse(text, (k, value, context) => {
    if (k !== field || typeof value !== 'number') return value;
    if (typeof context?.source !== 'string') throw new Error('JSON source context unavailable');
    return { [token]: context.source };
  });
  if (!Array.isArray(rows)) throw new Error('expected a top-level record array');
  const result = new Map();
  rows.forEach((row, index) => {
    if (!row || typeof row !== 'object' || Array.isArray(row) ||
        !Object.hasOwn(row, key) || !Object.hasOwn(row, field) ||
        typeof row[key] !== 'string' || !row[key].length) throw new Error('expected nonempty string row key and integer field');
    if (result.has(row[key])) throw new Error('duplicate row key');
    const raw = typeof row[field] === 'string' ? row[field] : row[field]?.[token];
    if (typeof raw !== 'string' || raw.length > 256 || !INTEGER.test(raw)) throw new Error('expected plain integer token or canonical integer string');
    result.set(row[key], { id: BigInt(raw), index });
  });
  return result;
}

export function auditHandoff(beforeText, afterText, key, field) {
  if (typeof key !== 'string' || typeof field !== 'string' || !key || !field || key === field) {
    throw new Error('distinct nonempty key and identifier fields required');
  }
  const before = indexRows(beforeText, key, field);
  const after = indexRows(afterText, key, field);
  if (!before.size) throw new Error('empty reference provides no identity evidence');
  const missing = [], added = [], changed = [];
  for (const [k, row] of before) {
    const next = after.get(k);
    if (!next) missing.push(row.index);
    else if (next.id !== row.id) changed.push({ before: row.index, after: next.index });
  }
  for (const [k, row] of after) if (!before.has(k)) added.push(row.index);
  return { reference_rows: before.size, delivered_rows: after.size,
    missing_reference_indices: missing, added_delivery_indices: added,
    changed_id_positions: changed, matched: !missing.length && !added.length && !changed.length };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    if (process.argv.length !== 6) throw new Error('usage: node json-id-handoff.mjs BEFORE AFTER ROW_KEY ID_FIELD');
    const [before, after, key, field] = process.argv.slice(2);
    const result = auditHandoff(readFileSync(before, 'utf8'), readFileSync(after, 'utf8'), key, field);
    console.log(JSON.stringify(result, null, 2));
    process.exitCode = result.matched ? 0 : 1;
  } catch (err) {
    console.error('Could not audit integer identity:', err.message);
    process.exitCode = 2;
  }
}
