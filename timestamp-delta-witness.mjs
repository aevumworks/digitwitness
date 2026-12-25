/** Compare exact uint64 timestamp deltas to a Number-before-subtract path. */
import { readFileSync, statSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const MAX_UINT64 = (1n << 64n) - 1n;

function exact(value) {
  if (typeof value !== 'string' || !/^(0|[1-9][0-9]{0,19})$/.test(value)) {
    throw new TypeError('timestamp must be a canonical uint64 decimal string');
  }
  const result = BigInt(value);
  if (result > MAX_UINT64) throw new RangeError('timestamp exceeds uint64');
  return result;
}

export function witness(values) {
  if (!Array.isArray(values) || values.length < 1 || values.length > 100_000) {
    throw new RangeError('expected 1–100000 timestamp strings in caller-declared order');
  }
  const intended = values.map(exact);
  const coerced = values.map(Number);
  const changedTimestamps = [];
  const distinct = new Map();
  let changedIntervals = 0, collapsedNonzeroIntervals = 0;
  for (let i = 0; i < intended.length; ++i) {
    const error = BigInt(coerced[i]) - intended[i];
    if (error !== 0n) changedTimestamps.push(i + 1);
    if (!distinct.has(coerced[i])) distinct.set(coerced[i], new Set());
    distinct.get(coerced[i]).add(values[i]);
    if (i) {
      const delta = intended[i] - intended[i-1];
      const n = BigInt(coerced[i] - coerced[i-1]);
      if (n !== delta) ++changedIntervals;
      if (n === 0n && delta !== 0n) ++collapsedNonzeroIntervals;
    }
  }
  return {
    timestamps: values.length,
    exactIntegerTimestamps: values.length - changedTimestamps.length,
    changedTimestampPositions: changedTimestamps,
    distinctExactTimestamps: new Set(values).size,
    distinctNumberTimestamps: distinct.size,
    newCollisionGroups: [...distinct.values()].filter(s => s.size > 1).length,
    intervals: Math.max(0, values.length-1),
    changedIntervals,
    collapsedNonzeroIntervals,
    scope: 'counterfactual Number coercion; no actual app or trace ordering observed',
  };
}

function main() {
  try {
    if (process.argv.length !== 3) throw new Error('usage: node timestamp-delta-witness.mjs timestamps.json');
    const file=statSync(process.argv[2]);
    if (!file.isFile() || file.size>16*1024*1024) throw new RangeError("expected a regular local JSON file within size budget");
    const data=readFileSync(process.argv[2]);
    if (data.length>16*1024*1024) throw new RangeError('local JSON exceeds size budget');
    const result=witness(JSON.parse(data.toString('utf8')));
    console.log(JSON.stringify(result,null,2));
    process.exitCode = +(result.changedTimestampPositions.length>0 || result.changedIntervals>0);
  } catch (e) { console.error(e.message); process.exitCode=2; }
}

if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) main();
