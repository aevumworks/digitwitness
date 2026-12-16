import assert from 'node:assert/strict';
import test from 'node:test';
import {reference, numeralMap} from './reference.mjs';

const fixed = {useGrouping: false, minimumFractionDigits: 4, maximumFractionDigits: 4};

test('a fractional input above 2^53 is never coerced to binary64', () => {
  assert.deepEqual(reference('+009007199254740993.0123', 'en-US', fixed), [
    {type: 'integer', value: '9007199254740993'},
    {type: 'decimal', value: '.'},
    {type: 'fraction', value: '0123'},
  ]);
});

test('preserve signed zero while respecting caller sign and rounding options', () => {
  const show = (s, options) => reference(s, 'en', options).map(p => p.value).join('');
  assert.equal(show('-00.000', fixed), '-0.0000');
  assert.equal(show('-0', {...fixed, signDisplay: 'never'}), '0.0000');
  assert.equal(show('-0.00001', fixed), '-0.0000');
  assert.equal(show('+1.23455', fixed), '1.2346');
});

test('reject non-string, loose, non-ASCII and out-of-range decimal inputs', () => {
  for (const bad of [null, undefined, 3, 1n, ['1'], {}, '', '+', ' 1', '1\n', '.2', '1.',
    '--1', '1e2', '1,000', 'NaN', 'Infinity', '１２', '٣', '−1']) {
    assert.throws(() => reference(bad, 'en'), TypeError);
  }
  assert.throws(() => reference('9'.repeat(400), 'en'), RangeError);
  assert.throws(() => reference('-0.' + '0'.repeat(400) + '1', 'en'), RangeError);
});

test('fail closed when formatToParts converts decimal strings to numbers', t => {
  const original = Intl.NumberFormat.prototype.formatToParts;
  t.mock.method(Intl.NumberFormat.prototype, 'formatToParts', function (value) {
    return original.call(this, Number(value));
  });
  assert.throws(() => reference('10', 'en'), /Exact decimal strings/);
});

for (const [system, glyphs] of [
  ['latn', '0123456789'], ['arab', '٠١٢٣٤٥٦٧٨٩'], ['mathbold', '𝟎𝟏𝟐𝟑𝟒𝟓𝟔𝟕𝟖𝟗'], ['hanidec', '〇一二三四五六七八九'],
]) {
  test(system + ' maps all numeral glyphs, independent of style', () => {
    const locale = 'en-u-nu-' + system;
    const digits = numeralMap(locale, {style: 'percent', minimumIntegerDigits: 4});
    assert.equal(digits.size, 10);
    assert.equal([...glyphs].map(g => digits.get(g)).join(''), '0123456789');
    const parts = reference('-9007199254740993.0123', locale, fixed);
    const display = parts.filter(p => ['integer', 'fraction'].includes(p.type)).map(p => p.value).join('');
    assert.equal([...display].map(g => digits.get(g)).join(''), '90071992547409930123');
  });
}

test('explicit option wins over locale extension, unsupported systems never silently fall back', () => {
  assert.equal(numeralMap('en-u-nu-latn', {numberingSystem: 'arab'}).get('٢'), '2');
  assert.throws(() => numeralMap('en-u-nu-roman'), RangeError);
  assert.throws(() => reference('12', 'en', {numberingSystem: 'unknown'}), RangeError);
});

for (const [label, altered] of [['duplicate', {'2': '1'}], ['multi-code-point', {'1': 'ab'}],
  ['non-positional', {'9876543210': 'wrong'}]]) {
  test('refuse ' + label + ' digit mappings', t => {
    const original = Intl.NumberFormat.prototype.formatToParts;
    t.mock.method(Intl.NumberFormat.prototype, 'formatToParts', function (value) {
      return Object.hasOwn(altered, value)
        ? [{type: 'integer', value: altered[value]}]
        : original.call(this, value);
    });
    assert.throws(() => numeralMap('en'), /Ambiguous or non-positional/);
  });
}
