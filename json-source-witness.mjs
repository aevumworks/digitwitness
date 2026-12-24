import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {diagnose} from './diagnose.mjs';

// This is an observation-only parse, not a replacement for the app's schema.
export function captureFields(raw, fields) {
  if (!fields.length || new Set(fields).size !== fields.length) {
    throw new Error('Select distinct top-level numeric fields');
  }
  const tagged = new WeakSet();
  const root = JSON.parse(raw, (_key, value, context) => {
    if (typeof value !== 'number') return value;
    if (typeof context?.source !== 'string') {
      throw new Error('This runtime does not provide JSON.parse reviver source text');
    }
    const witness = {source: context.source, value};
    tagged.add(witness);
    return witness;
  });
  if (!root || typeof root !== 'object' || Array.isArray(root) || tagged.has(root)) {
    throw new Error('Expected a JSON object');
  }
  const locale = 'en-US';
  const options = {useGrouping: false, maximumFractionDigits: 20};
  const formatter = new Intl.NumberFormat(locale, options);
  return fields.map(field => {
    if (!Object.hasOwn(root,field) || !tagged.has(root[field])) {
      throw new Error('Selected field must be a JSON number: ' + field);
    }
    const {source,value} = root[field];
    if (!/^-?(?:0|[1-9][0-9]*)(?:\.[0-9]{1,20})?$/.test(source) || !Number.isFinite(value)) {
      throw new Error('Selected field is outside the finite fixed-point demo: ' + field);
    }
    const format = (kind, arg, text) => diagnose({
      input: source, locale, options,
      argument: {kind,text}, parts: formatter.formatToParts(arg),
    });
    return {
      field, source,
      parsedNumber: format('number',value,Object.is(value,-0)?'-0':String(value)),
      sourceString: format('string',source,source),
    };
  });
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const [file,...fields] = process.argv.slice(2);
    if (!file || !fields.length) throw new Error('Usage: node json-source-witness.mjs FILE FIELD [FIELD ...]');
    const raw = readFileSync(file,'utf8').replace(/^\uFEFF/u,'');
    process.stdout.write(JSON.stringify({scope:'formatter_only',fields:captureFields(raw,fields)},null,2)+'\n');
  } catch (error) {
    console.error(String(error));
    process.exitCode=2;
  }
}
