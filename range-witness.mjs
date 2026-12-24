import fs from 'node:fs';
import {pathToFileURL} from 'node:url';
import {reference} from './reference.mjs';
import {diagnose} from './diagnose.mjs';

const compact = parts => parts.map(({type, value, source}) => ({type, value, source}));
const text = parts => parts.map(p => p.value).join('');
const equal = (a,b) => JSON.stringify(a) === JSON.stringify(b);

function requireExactRange() {
  const probe = new Intl.NumberFormat('en-US', {
    numberingSystem:'latn', useGrouping:false, maximumFractionDigits:0,
  });
  const parts = probe.formatRangeToParts('9007199254740992','9007199254740993');
  if (!parts.some(p => p.type==='integer' && p.source==='startRange' && p.value==='9007199254740992') ||
      !parts.some(p => p.type==='integer' && p.source==='endRange' && p.value==='9007199254740993')) {
    throw new Error('Exact decimal string range formatting is unavailable');
  }
}

function argumentValue(observation) {
  // The scalar diagnostic already validated the captured kind/text and
  // canonical Number syntax before this conversion.
  if (observation.kind==='string') return observation.text;
  if (observation.kind==='bigint') return BigInt(observation.text);
  return Number(observation.text);
}

export function diagnoseRange({input, locale='en-US', options={}, arguments:observations, parts, visible, accessible}) {
  if (!Array.isArray(input) || input.length!==2) throw new TypeError('expected two intended endpoints');
  for (const endpoint of input) {
    if (typeof endpoint!=='string' || endpoint.length>256) throw new TypeError('invalid endpoint');
    reference(endpoint,locale,options);
  }
  requireExactRange();
  const formatter = new Intl.NumberFormat(locale,options);
  const expectedParts = compact(formatter.formatRangeToParts(...input));
  const expected = text(expectedParts);
  const result = {expected, expectedParts, approximate:expectedParts.some(p=>p.type==='approximatelySign')};
  if (observations==null) return {...result,first:'insufficient_evidence',missing:'arguments'};
  if (!Array.isArray(observations) || observations.length!==2 || observations.some(a=>!a || typeof a.text!=='string' || a.text.length>256))
    throw new TypeError('expected two captured arguments');
  const scalar = observations.map((argument,i)=>diagnose({input:input[i],locale,options,argument}));
  result.endpointTextValueChanged = scalar.map(r=>r.argumentTextValueChanged);
  const argumentParts = compact(formatter.formatRangeToParts(...observations.map(argumentValue)));
  result.argumentParts = argumentParts;
  if (!equal(expectedParts,argumentParts)) return {...result,first:'input_coercion'};
  if (parts==null) return {...result,first:'insufficient_evidence',missing:'parts'};
  if (!Array.isArray(parts) || !parts.every(p=>p && typeof p.type==='string' && typeof p.value==='string' &&
      ['startRange','endRange','shared'].includes(p.source))) throw new TypeError('invalid observed range parts');
  if (!equal(expectedParts,compact(parts))) return {...result,first:'formatter_parts'};
  if (visible==null) return {...result,first:'insufficient_evidence',missing:'visible'};
  if (typeof visible!=='string') throw new TypeError('invalid visible text');
  if (visible!==expected) return {...result,first:'visible_text'};
  if (accessible==null) return {...result,first:'insufficient_evidence',missing:'accessible'};
  if (typeof accessible!=='string') throw new TypeError('invalid accessible text');
  if (accessible!==expected) return {...result,first:'accessible_name'};
  return {...result,first:'none'};
}

if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) {
  try {
    if (process.argv.length!==3) throw new TypeError('usage: node range-witness.mjs capture.json');
    const path=process.argv[2];
    if (fs.statSync(path).size>100_000) throw new RangeError('capture exceeds byte budget');
    const result=diagnoseRange(JSON.parse(fs.readFileSync(path,'utf8')));
    console.log(JSON.stringify(result,null,2));
  } catch (error) {
    console.error(error.message);
    process.exitCode=2;
  }
}
