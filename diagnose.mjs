import { reference } from './reference.mjs';

const compact = parts => parts.map(({type,value})=>({type,value}));
const equal = (a,b) => JSON.stringify(a) === JSON.stringify(b);
const decimal = /^([+-]?)(\d+)(?:\.(\d+))?(?:e([+-]?\d+))?$/u;

function representation(value) {
  const m=decimal.exec(value);
  if (!m) return null;
  // Exponents only reach this function from an already validated canonical
  // finite Number capture. The intended input and string/BigInt captures
  // still have fixed-point syntax. Compare decimal text, not binary bits.
  const [,sign,integer,fraction='',exponent='0']=m;
  const digits=(integer+fraction).replace(/^0+/u,'');
  if (!digits) return [sign==='-'?'-':'','0',0].join(':');
  const coefficient=digits.replace(/0+$/u,'');
  const power=Number(exponent)-fraction.length+digits.length-coefficient.length;
  return [sign==='-'?'-':'',coefficient,power].join(':');
}

function formatArgument(observation, locale, options) {
  if (!observation || typeof observation.text!=='string') throw new TypeError('expected captured argument text');
  const {kind,text}=observation;
  if (kind==='string') return reference(text,locale,options);
  let value;
  if (kind==='bigint' && /^[+-]?\d+$/u.test(text)) value=BigInt(text);
  else if (kind==='number') {
    value=Number(text);
    if (!Number.isFinite(value) || (text!=='-0' && String(value)!==text))
      throw new TypeError('expected finite Number with its canonical String(value), or -0');
  } else throw new TypeError('invalid captured argument');
  return compact(new Intl.NumberFormat(locale,options).formatToParts(value));
}

function firstTextDifference(expected, observed) {
  const a=expected[Symbol.iterator](), b=observed[Symbol.iterator]();
  const label=c=>c===undefined ? null :
    'U+'+c.codePointAt(0).toString(16).toUpperCase().padStart(4,'0');
  for (let codePointIndex=0;;codePointIndex++) {
    const left=a.next(), right=b.next();
    if (left.done && right.done) return null;
    if (left.value!==right.value) return {
      codePointIndex, expected:label(left.value), observed:label(right.value),
    };
  }
}

export function diagnose({input,locale='en-US',options={},argument,parts,visible,accessible}) {
  const expectedParts=compact(reference(input,locale,options));
  const expected=expectedParts.map(p=>p.value).join('');
  const result={expected,expectedParts};
  if (argument===undefined || argument===null) return {...result,first:'insufficient_evidence',missing:'argument'};
  const argumentParts=formatArgument(argument,locale,options);
  const ra=representation(input),rb=representation(argument.text);
  result.observedArgument=argument;
  result.argumentTextValueChanged=ra!==null && rb!==null ? ra!==rb : null;
  if (!equal(expectedParts,argumentParts)) return {...result,first:'input_coercion',argumentParts};
  if (parts===undefined || parts===null) return {...result,first:'insufficient_evidence',missing:'parts'};
  if (!Array.isArray(parts) || !parts.every(p=>p && typeof p.type==='string' && typeof p.value==='string'))
    throw new TypeError('invalid observed formatter parts');
  if (!equal(expectedParts,compact(parts))) return {...result,first:'formatter_parts'};
  if (visible===undefined || visible===null) return {...result,first:'insufficient_evidence',missing:'visible'};
  if (typeof visible!=='string') throw new TypeError('expected visible logical text');
  if (visible!==expected) return {...result,first:'visible_text',textDifference:firstTextDifference(expected,visible)};
  if (accessible===undefined || accessible===null)
    return {...result,first:'insufficient_evidence',missing:'accessible'};
  if (typeof accessible!=='string') throw new TypeError('expected accessible name');
  if (accessible!==expected) return {...result,first:'accessible_name',textDifference:firstTextDifference(expected,accessible)};
  return {...result,first:'none'};
}
