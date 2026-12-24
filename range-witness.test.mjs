import test from 'node:test';
import assert from 'node:assert/strict';
import {diagnoseRange} from './range-witness.mjs';

const input=['9007199254740992','9007199254740993'];
const options={useGrouping:false,maximumFractionDigits:0};
const args=input.map(x=>({kind:'string',text:x}));

test('integer endpoint coercion turns a real range into approximation',()=>{
  for (const locale of ['en-US','fr-FR','ja-JP','ar-EG']) {
    const result=diagnoseRange({input,locale,options,arguments:input.map(x=>({kind:'number',text:String(Number(x))}))});
    assert.equal(result.first,'input_coercion');
    assert.deepEqual(result.endpointTextValueChanged,[false,true]);
    assert.equal(result.approximate,false);
    assert.equal(result.argumentParts.some(p=>p.type==='approximatelySign'),true);
  }
});

test('intentional shared rounding is not a discrepancy',()=>{
  const input=['1.1','1.2'];
  const observations=input.map(x=>({kind:'string',text:x}));
  const parts=new Intl.NumberFormat('en-US',options).formatRangeToParts(...input);
  const displayed=parts.map(p=>p.value).join('');
  const result=diagnoseRange({input,options,arguments:observations,parts,visible:displayed,accessible:displayed});
  assert.equal(result.first,'none');
  assert.equal(result.approximate,true);
  assert.deepEqual(result.endpointTextValueChanged,[false,false]);
});

test('losing source attribution can keep identical visible text',()=>{
  const parts=new Intl.NumberFormat('en-US',options).formatRangeToParts(...input);
  const wrong=parts.map(p=>({...p,source:'shared'}));
  assert.equal(diagnoseRange({input,options,arguments:args,parts:wrong}).first,'formatter_parts');
  assert.equal(diagnoseRange({input,options,arguments:args,parts,visible:'wrong'}).first,'visible_text');
  assert.equal(diagnoseRange({input,options,arguments:args}).first,'insufficient_evidence');
});

test('invalid and unknown captures are not invented',()=>{
  assert.throws(()=>diagnoseRange({input:['bad','1']}));
  assert.throws(()=>diagnoseRange({input,arguments:[{kind:'number',text:'9007199254740993'},args[1]]}));
  assert.equal(diagnoseRange({input}).missing,'arguments');
});
