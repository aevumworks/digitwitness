import { reference } from './reference.mjs';
import { diagnose } from './diagnose.mjs';
import { pathToFileURL } from 'node:url';

const exact={useGrouping:false,maximumFractionDigits:8};
const center={useGrouping:false,maximumFractionDigits:2};
const string = text => ({kind:'string',text});
const number = value => ({kind:'number',text:Object.is(value,-0) ? '-0' : String(value)});
const joined = parts => parts.map(p => p.value).join('');
const generator = (input, locale='en-US', options=exact) => {
  const parts=reference(input,locale,options);
  const visible=joined(parts);
  return {input,locale,options,argument:string(input),parts,visible,accessible:visible};
};
const wheels = (parts, render) => parts.map(p=>
  ['integer','fraction'].includes(p.type) ? render(p.value) : p.value
).join('');

export function cases() {
  const latin=generator('123.456');
  const astral=generator('120.5','en-u-nu-mathbold');
  const arabic=generator('-120.5','ar-EG-u-nu-arab');
  const large=generator('9007199254740993');
  const wrongParts=reference('9007199254740992','en-US',exact);
  const rounded=generator('1.00001','en-US',center);
  const carry=generator('0.9999');
  const wrongCarry=reference('1.9999','en-US',exact);
  return [
    ['unchanged',latin,'none'],
    ['astral_clean',astral,'none'],
    ['arabic_clean',arabic,'none'],
    ['coercion_both_channels_agree', {...large,argument:number(Number(large.input)),parts:wrongParts,
                                     visible:joined(wrongParts),accessible:joined(wrongParts)},'input_coercion'],
    ['different_argument_same_display',{...rounded,argument:number(1)},'none'],
    ['utf16_slots',{...astral,visible:wheels(astral.parts,t=>t.split('').map(x=>
      /[\uD800-\uDFFF]/u.test(x)?'□':x).join(''))},'visible_text'],
    ['ascii_only_digit_cast',{...arabic,visible:wheels(arabic.parts,t=>Array.from(t,x=>
      Number.isNaN(parseInt(x,10))?'□':x).join(''))},'visible_text'],
    ['stale_accessibility',{...latin,accessible:'122.456'},'accessible_name'],
    ['carry_then_rejoin',{...carry,parts:wrongCarry,visible:joined(wrongCarry),
                          accessible:joined(wrongCarry)},'formatter_parts'],
    ['missing_visible',{...latin,visible:undefined,accessible:'122.456'},'insufficient_evidence'],
  ];
}

export function report() {
  return cases().map(([id, observation, expected])=>({
    id,expected,predicted:diagnose(observation).first,locale:observation.locale}));
}

if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) {
  const rows=report();
  console.log(JSON.stringify(rows,null,2));
  if (rows.some(r=>r.predicted!==r.expected)) process.exitCode=1;
}
