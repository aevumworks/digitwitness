// Run with node intl-sweep.mjs. Positive integers only; this is not a locale parser.
import assert from 'node:assert/strict';

const locale = 'en-US';
const options = { useGrouping: false, maximumFractionDigits: 0 };
const safe = '9007199254740991';
const probe = '9007199254740993'; // 2^53 + 1: converting it to Number loses the last bit.
const rounded = '9007199254740992';
const permutation = '9876543210';
const ids = Intl.supportedValuesOf('numberingSystem').sort();
const skipped = [];
const rows = [];

assert.equal(String(Number(probe)), rounded);
assert.equal(String(BigInt(probe)), probe);
assert.equal(String(Number(safe)), safe);

for (const id of ids) {
  const f = new Intl.NumberFormat(locale, { ...options, numberingSystem: id });
  const resolved = f.resolvedOptions().numberingSystem;
  if (resolved !== id) {
    skipped.push({ id, resolved, reason: 'fallback' });
    continue;
  }
  const digits = Array.from({ length: 10 }, (_, i) => f.format(i));
  if (new Set(digits).size !== 10 || digits.some(d => [...d].length !== 1)) {
    skipped.push({ id, digits, reason: 'not ten distinct single-code-point digits' });
    continue;
  }

  const map = new Map(digits.map((d, i) => [d, String(i)]));
  const decode = parts => Array.from(parts, d => map.get(d) ?? '?').join('');
  const sample = f.format(BigInt(permutation));
  const matches = cast => digits.filter((d, i) => cast(d) === i).length;
  const exactText = f.format(BigInt(probe));
  const stringText = f.format(probe);
  const numberText = f.format(Number(probe));

  // Controls independent of string-input preservation, which differs across runtimes.
  for (const x of [safe, Number(safe), BigInt(safe)]) {
    assert.equal(decode(f.format(x)), safe, id + ': safe integer');
  }
  assert.equal(decode(exactText), probe, id + ': BigInt');
  assert.equal(decode(numberText), rounded, id + ': rounded Number');
  assert.equal(decode(sample), permutation, id + ': digit permutation');
  rows.push({
    id, digits: digits.join(''),
    ndDigits: digits.filter(d => /^\p{Nd}$/u.test(d)).length,
    parseIntMatches: matches(d => Number.parseInt(d, 10)),
    numberMatches: matches(Number),
    codePointMap: decode(sample) === permutation,
    utf16UnitMap: decode(sample.split('')) === permutation,
    stringMatchesBigInt: stringText === exactText,
    numberMatchesBigInt: numberText === exactText,
    decoded: { string: decode(stringText), bigint: decode(exactText), number: decode(numberText) },
  });
}

// Do not count a missing script or a fallback to Latin as an executed control.
const controls = {
  latn: [10, 10, 10, true],
  arab: [10, 0, 0, true],
  mathbold: [10, 0, 0, false],
  hanidec: [0, 0, 0, true],
};
const checked = [];
for (const [id, expected] of Object.entries(controls)) {
  const row = rows.find(r => r.id === id);
  if (!row) continue;
  assert.deepEqual([row.ndDigits, row.parseIntMatches, row.numberMatches, row.utf16UnitMap],
    expected, id + ': glyph control');
  checked.push(id);
}
assert.ok(checked.includes('latn'), 'Missing Latin baseline');
const count = predicate => rows.filter(predicate).length;
const { node, v8, icu, cldr, unicode } = process.versions;
console.log(JSON.stringify({
  runtime: { node, v8, icu, cldr, unicode },
  scope: 'This Node runtime only. Each reported system counts once, not weighted by usage.',
  locale, options, inputs: { safe, probe, rounded, permutation }, checked, skipped,
  summary: {
    advertised: ids.length, tested: rows.length,
    parseIntNotAllTen: count(r => r.parseIntMatches !== 10),
    numberNotAllTen: count(r => r.numberMatches !== 10),
    nonNd: count(r => r.ndDigits !== 10),
    codePointMapFailures: count(r => !r.codePointMap),
    utf16UnitMapFailures: count(r => !r.utf16UnitMap),
    stringMatchesBigInt: count(r => r.stringMatchesBigInt),
    numberDiffersFromBigInt: count(r => !r.numberMatchesBigInt),
  },
  rows,
}, null, 2));
