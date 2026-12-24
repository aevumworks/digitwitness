import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { diagnose } from './diagnose.mjs';

// Build observations through native Intl rather than using the reference under test.
function capture(input, value = input, options = {}, locale = 'en-US') {
  const format = new Intl.NumberFormat(locale, options);
  const text = Object.is(value, -0) ? '-0' : String(value);
  return {
    input, locale, options, argument: {kind: typeof value, text},
    parts: format.formatToParts(value),
    visible: format.format(value), accessible: format.format(value),
  };
}

const unsafe = '9007199254740993';
const integerPolicy = {useGrouping: false, maximumFractionDigits: 0};

test('exact BigInt and string representations agree above the safe integer limit', () => {
  for (const value of [BigInt(unsafe), unsafe]) {
    const result = diagnose(capture(unsafe, value, integerPolicy));
    assert.equal(result.expected, unsafe);
    assert.equal(result.first, 'none');
  }
});

test('coercion precedes agreeing but incorrect visible and accessible values', () => {
  const observation = capture(unsafe, Number(unsafe), integerPolicy);
  assert.equal(observation.visible, '9007199254740992');
  assert.equal(observation.accessible, observation.visible);
  const result = diagnose(observation);
  assert.equal(result.expected, unsafe);
  assert.equal(result.first, 'input_coercion');
  assert.equal(result.argumentTextValueChanged, true);
});

test('declared rounding can conceal numeric loss without excusing a stale label', () => {
  const input = '1.00000000000000001';
  const observation = capture(input, Number(input), {maximumFractionDigits: 2});
  const result = diagnose(observation);
  assert.equal(result.first, 'none');
  assert.equal(result.argumentTextValueChanged, true);
  assert.equal(diagnose({...observation, accessible: input}).first, 'accessible_name');
});

test('normalizing redundant fractional zeros is not a change of numeric value', () => {
  const result = diagnose(capture('12.500', 12.5));
  assert.equal(result.first, 'none');
  assert.equal(result.argumentTextValueChanged, false);
});

test('native rounding across an integer boundary is not a stale fractional wheel', () => {
  const o = capture('0.9999', '0.9999', {maximumFractionDigits: 3});
  assert.equal(o.visible, '1');
  assert.equal(diagnose(o).first, 'none');
  assert.equal(diagnose({...o, visible: '1.9999', accessible: '1.9999'}).first, 'visible_text');
});

test('parts retain semantics even if joined text looks right', () => {
  const o = capture('12.5');
  const parts = o.parts.map(p => p.type === 'fraction' ? {...p, type: 'integer'} : p);
  assert.equal(parts.map(p => p.value).join(''), o.visible);
  assert.equal(diagnose({...o, parts}).first, 'formatter_parts');
});

test('stale formatter output is upstream of a stale visual and label', () => {
  const o = capture('12.5');
  const stale = capture('11.5');
  assert.equal(diagnose({...stale, input: o.input, argument: o.argument}).first, 'formatter_parts');
});

test('logical text preserves an Arabic directional mark, not just visible digits', () => {
  const o = capture('-1234.5', -1234.5, {}, 'ar-EG-u-nu-arab');
  const stripped = o.visible.replace(/[\u061c\u200e\u200f]/gu, '');
  assert.notEqual(stripped, o.visible);
  assert.equal(diagnose(o).first, 'none');
  assert.equal(diagnose({...o, visible: stripped}).first, 'visible_text');
  assert.equal(diagnose({...o, accessible: stripped}).first, 'accessible_name');
});

test('missing earlier captures prevent attributing a first divergence downstream', () => {
  for (const missing of ['argument', 'parts', 'visible', 'accessible']) {
    const o = capture('84');
    o.accessible = 'stale';
    delete o[missing];
    const result = diagnose(o);
    assert.equal(result.first, 'insufficient_evidence', missing);
    assert.equal(result.missing, missing);
  }
});

test('a later missing capture does not erase an established earlier fault', () => {
  const o = capture('84');
  assert.equal(diagnose({...o, visible: '', accessible: null}).first, 'visible_text');
  assert.equal(diagnose({...o, accessible: ''}).first, 'accessible_name');
  assert.equal(diagnose({...o, parts: [], visible: null}).first, 'formatter_parts');
});

test('noncanonical Number capture is not proof of where rounding occurred', () => {
  const o = capture(unsafe, Number(unsafe), integerPolicy);
  assert.throws(() => diagnose({...o, argument: {kind: 'number', text: unsafe}}), TypeError);
});

test('CLI diagnoses a JSON observation without parsing the source decimal as a Number', () => {
  const cli = fileURLToPath(new URL('./diagnose-cli.mjs', import.meta.url));
  const input = JSON.stringify(capture(unsafe, Number(unsafe), integerPolicy));
  const run = spawnSync(process.execPath, [cli], {input, encoding: 'utf8'});
  assert.equal(run.status, 0, run.stderr);
  const result = JSON.parse(run.stdout);
  assert.equal(result.first, 'input_coercion');
  assert.equal(result.expected, unsafe);
});

test('visible differences distinguish an invisible separator from a wrong digit', () => {
  const o = capture('1234', '1234', {}, 'fr-FR');
  assert.equal(o.visible, '1\u202f234');
  for (const [visible, witness] of [
    ['1 234', {codePointIndex: 1, expected: 'U+202F', observed: 'U+0020'}],
    ['1\u202f235', {codePointIndex: 4, expected: 'U+0034', observed: 'U+0035'}],
  ]) {
    const result = diagnose({...o, visible, accessible: null});
    assert.equal(result.first, 'visible_text');
    assert.deepEqual(result.textDifference, witness);
  }
});

test('accessible witness uses code points rather than UTF-16 offsets', () => {
  const o = capture('120.5', '120.5', {}, 'en-u-nu-mathbold');
  const chars = Array.from(o.accessible);
  assert.equal(chars.slice(0,4).join('').length, 7);
  const result = diagnose({...o, accessible: chars.slice(0,4).join('')+'𝟔'});
  assert.equal(result.first, 'accessible_name');
  assert.deepEqual(result.textDifference,
    {codePointIndex: 4, expected: 'U+1D7D3', observed: 'U+1D7D4'});
});

test('a trailing bidi mark and end of string are distinguishable', () => {
  const o = capture('84');
  assert.deepEqual(diagnose({...o, accessible: o.accessible+'\u200f'}).textDifference,
    {codePointIndex: 2, expected: null, observed: 'U+200F'});
  assert.deepEqual(diagnose({...o, visible: '8'}).textDifference,
    {codePointIndex: 1, expected: 'U+0034', observed: null});
  assert.equal('textDifference' in diagnose({...o, visible: undefined}), false);
  assert.equal('textDifference' in diagnose({...o, parts: []}), false);
  assert.equal('textDifference' in diagnose(o), false);
});


test('canonical scientific Number captures retain exact decimal-text comparison', () => {
  const cases = [
    ['1000000000000000000000', '1e+21', false, 'none'],
    ['1000000000000000000001', '1e+21', true, 'input_coercion'],
    ['-1000000000000000000001', '-1e+21', true, 'input_coercion'],
    ['0.0000001000', '1e-7', false, 'none'],
    ['0.000000100000000000000001', '1e-7', true, 'none'],
    ['-0.000000100000000000000001', '-1e-7', true, 'none'],
  ];
  for (const [input, spelling, changed, first] of cases) {
    const o = capture(input, Number(input), {useGrouping: false, maximumFractionDigits: 20});
    assert.equal(o.argument.text, spelling, input);
    const d = diagnose(o);
    assert.equal(d.argumentTextValueChanged, changed, input);
    assert.equal(d.first, first, input);
  }
});

test('scientific capture support does not relax fixed-point inputs or canonical Numbers', () => {
  const o = capture('1000000000000000000000', 1e21);
  assert.throws(() => diagnose({...o, input: '1e+21'}), TypeError);
  assert.throws(() => diagnose({...o, argument: {kind:'number', text:'1e21'}}), TypeError);
  assert.throws(() => diagnose({...o, argument: {kind:'string', text:'1e+21'}}), TypeError);
  assert.equal(diagnose(capture('-0.0000', -0)).argumentTextValueChanged, false);
  assert.equal(diagnose(capture('-0.0000', 0)).argumentTextValueChanged, true);
});
