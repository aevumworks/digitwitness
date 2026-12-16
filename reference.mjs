// The reference is the host's exact-string Intl implementation, not a CLDR snapshot.
// Never fall back to Number: it can create exactly the digit changes being measured.
const decimal = /^[+-]?[0-9]+(?:\.[0-9]+)?$/;

function requireExactStrings() {
  const probe = new Intl.NumberFormat('en-US', {
    numberingSystem: 'latn',
    useGrouping: false,
    minimumFractionDigits: 4,
    maximumFractionDigits: 4,
  });
  for (const [input, expected] of [
    ['9007199254740993', '9007199254740993.0000'],
    ['9007199254740993.0123', '9007199254740993.0123'],
    ['-0.0000', '-0.0000'],
  ]) {
    if (probe.formatToParts(input).map(p => p.value).join('') !== expected) {
      throw new Error('Exact decimal strings are not supported by this Intl.NumberFormat runtime');
    }
  }
}

function resolve(locale, options) {
  const formatter = new Intl.NumberFormat(locale, options);
  const resolved = formatter.resolvedOptions();
  // An unsupported nu extension/option can silently fall back to Latin digits.
  const requested = options.numberingSystem ??
    (typeof locale === 'string' || locale instanceof Intl.Locale
      ? new Intl.Locale(locale).numberingSystem : undefined);
  if (requested != null && String(requested).toLowerCase() !== resolved.numberingSystem) {
    throw new RangeError('Unsupported numbering system: ' + requested);
  }
  return formatter;
}

/** Accept fixed-point ASCII strings only. Rounding and sign display follow options. */
export function reference(input, locale, options = {}) {
  if (typeof input !== 'string' || !decimal.test(input)) {
    throw new TypeError('Expected a signed or unsigned ASCII decimal string');
  }
  // Reject subnormal-scale inputs rather than risk silent conversion to zero.
  if (/^[+-]?0+\.0{307,}[1-9]/.test(input)) {
    throw new RangeError('Decimal magnitude outside the supported range');
  }
  requireExactStrings();
  const parts = resolve(locale, options).formatToParts(input);
  if (parts.some(p => p.type === 'nan' || p.type === 'infinity')) {
    throw new RangeError('Decimal magnitude outside the supported range');
  }
  return parts.map(({type, value}) => ({type, value}));
}

/** Invert a positional single-code-point numeral system. Do not infer from Unicode ranges. */
export function numeralMap(locale, options = {}) {
  const resolved = resolve(locale, options).resolvedOptions();
  // Currency, percent, padding and compact notation must not affect this probe.
  const plain = new Intl.NumberFormat(resolved.locale, {
    numberingSystem: resolved.numberingSystem,
    useGrouping: false,
  });
  const reject = () => {
    throw new RangeError('Ambiguous or non-positional digits: ' + resolved.numberingSystem);
  };
  function integer(ascii) {
    const parts = plain.formatToParts(ascii);
    if (parts.length !== 1 || parts[0].type !== 'integer') reject();
    return parts[0].value;
  }
  const digits = new Map();
  for (const ascii of '0123456789') {
    const glyph = integer(ascii);
    if ([...glyph].length !== 1 || digits.has(glyph)) reject();
    digits.set(glyph, ascii);
  }
  for (const ascii of ['9876543210', '1023456789', '10011']) {
    const expected = [...ascii].map(digit => plain.format(digit)).join('');
    if (integer(ascii) !== expected) reject();
  }
  return digits;
}
