// Optional offline replay. Node 24, Git; no React, npm install or vendored source.
// git clone https://github.com/daformat/react-number-flow-input.git upstream
// git -C upstream checkout --detach e9b83a4ed3efadd2d55291c0ca878e4381c2ccb5
// node replay-input.mjs upstream
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const repo = 'daformat/react-number-flow-input';
const commit = 'e9b83a4ed3efadd2d55291c0ca878e4381c2ccb5';
if (!process.argv[2]) throw Error('Usage: node replay-input.mjs PATH_TO_PINNED_CHECKOUT');
const cwd = resolve(process.argv[2]);
const head = execFileSync('git', ['rev-parse', 'HEAD'], { cwd, encoding: 'utf8' }).trim();
assert.equal(head, commit, 'Checkout is not at the pinned revision');

async function load(name, expected) {
  const path = resolve(cwd, 'src', 'utils', name);
  const source = readFileSync(path, 'utf8').replaceAll('\r\n', '\n');
  const digest = createHash('sha256').update(source).digest('hex');
  assert.equal(digest, expected, 'Unexpected source content: ' + name);
  return import(pathToFileURL(path).href);
}

const { sanitizeValueProp } = await load('textCleaning.ts',
  '8db468723f3cebdf4669226a62052b43265f5957bf8b1378d4e334c053cde186');
const { formatValue, getLocaleSeparators } = await load('formatting.ts',
  'd2124269829ab53be00ffb9e2fda90f8d5db365ed22fc34b1118d30339ba0b32');

// Replay helper arguments from src/NumberFlowInput.tsx:204-213,241-254,275-312.
// No component mount, DOM, animation, paste, events or callbacks are observed.
const locale = 'en-US';
const autoAddLeadingZero = false;
const separators = getLocaleSeparators(locale);
const intl = new Intl.NumberFormat(locale);
const rows = ['0.9999', '999.9995', '999.9994'].map(input => {
  const raw = sanitizeValueProp(input, autoAddLeadingZero);
  const render = format => formatValue(raw, { locale, format, autoAddLeadingZero, separators });
  const formatted = render(true);
  // These inputs have <4 integer digits; grouping must not change their text.
  return { input, raw, intlOnly: intl.format(Number(raw)), formatted,
    unformatted: render(false), preserved: formatted === input };
});
console.log(JSON.stringify({ repo, commit, node: process.version, icu: process.versions.icu,
  locale, autoAddLeadingZero, separators, rows }, null, 2));

// Successful exit means the pinned observations reproduced, not that the
// formatter passed a correctness test.
assert.deepEqual(rows.map(r => r.formatted), ['1.9999', '1,000.9995', '999.9994']);
assert.ok(rows.every(r => r.raw === r.input && r.unformatted === r.input));
