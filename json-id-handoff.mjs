// Compare exact integer identity across two local JSON record arrays.
import { readFileSync, statSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const INTEGER = /^-?(0|[1-9][0-9]*)$/;
const MAX_BYTES = 16 * 1024 * 1024;

// Decode bytes without replacement before comparing independent identities.
function readInput(path) {
  const stat = statSync(path);
  if (!stat.isFile() || stat.size > MAX_BYTES)
    throw new Error('expected a local ordinary JSON file within the input budget');
  const raw = readFileSync(path);
  if (raw.length > MAX_BYTES) throw new Error('JSON exceeds input budget');
  // Retain a leading BOM so JSON.parse applies its existing syntax policy.
  try {
    return new TextDecoder('utf-8', {fatal: true, ignoreBOM: true}).decode(raw);
  } catch {
    throw new Error('invalid UTF-8 in input JSON');
  }
}

// JSON.parse already validated syntax. Inspect names before relying on its
// last-value-wins object representation. Each object owns its own name set.
function reviewMemberNames(text, rejectNulMemberNames) {
  const stack = [];
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (c === '{') stack.push(new Set());
    else if (c === '[') stack.push(null);
    else if (c === '}' || c === ']') stack.pop();
    else if (c === '"') {
      const start = i;
      while (++i < text.length) {
        if (text[i] === '\\') i++;
        else if (text[i] === '"') break;
      }
      let next = i + 1;
      while (next < text.length && /[ \t\r\n]/.test(text[next])) next++;
      if (text[next] === ':') {
        const names = stack.at(-1);
        const name = JSON.parse(text.slice(start, i + 1));
        if (names.has(name)) throw new Error('duplicate JSON member name');
        if (rejectNulMemberNames && name.includes('\u0000'))
          throw new Error('NUL in JSON member name is not allowed by the selected policy');
        names.add(name);
      }
    }
  }
}

function indexRows(text, key, field, rejectNulMemberNames) {
  if (typeof text !== 'string' || Buffer.byteLength(text) > MAX_BYTES) throw new Error('JSON exceeds input budget');
  const token = Symbol('numeric token');
  const rows = JSON.parse(text, (k, value, context) => {
    if (k !== field || typeof value !== 'number') return value;
    if (typeof context?.source !== 'string') throw new Error('JSON source context unavailable');
    return { [token]: context.source };
  });
  reviewMemberNames(text, rejectNulMemberNames);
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

export function auditHandoff(beforeText, afterText, key, field, {rejectNulMemberNames = false} = {}) {
  if (typeof key !== 'string' || typeof field !== 'string' || !key || !field || key === field) {
    throw new Error('distinct nonempty key and identifier fields required');
  }
  const before = indexRows(beforeText, key, field, rejectNulMemberNames);
  const after = indexRows(afterText, key, field, rejectNulMemberNames);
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
    const args = process.argv.slice(2);
    const rejectNulMemberNames = args.length === 5 && args[4] === '--reject-nul-member-names';
    if (args.length !== 4 && !rejectNulMemberNames)
      throw new Error('usage: node json-id-handoff.mjs BEFORE AFTER ROW_KEY ID_FIELD [--reject-nul-member-names]');
    const [before, after, key, field] = args;
    const result = auditHandoff(readInput(before), readInput(after), key, field, {rejectNulMemberNames});
    console.log(JSON.stringify(result, null, 2));
    process.exitCode = result.matched ? 0 : 1;
  } catch (err) {
    console.error('Could not audit integer identity:', err.message);
    process.exitCode = 2;
  }
}

