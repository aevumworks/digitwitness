import {test} from 'node:test';
import assert from 'node:assert/strict';
import {audit} from './sqlite-integer-transition-audit.mjs';
import {MIN,MAX} from './sqlite-integer-sum-audit.mjs';
import {spawnSync} from 'node:child_process';
import {mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {join} from 'node:path';
import {tmpdir} from 'node:os';

test('native integer update boundaries agree with the exact reference until overflow',()=>{
  for(const start of [MIN,MIN+1n,-1n,0n,1n,MAX-1n,MAX]){
    for(const d of [-2n,-1n,0n,1n,2n]){
      const r=audit({initial:String(start),deltas:[String(d)]});
      const expected=start+d,inside=expected>=MIN&&expected<=MAX;
      assert.equal(r.first_outside_int64,inside?null:0);
      assert.equal(r.all_steps_exact,inside);
      for(const variant of [r.loose,r.strict]){
        assert.equal(variant.length,1);
        assert.equal(variant[0].expected,String(expected));
        assert.equal(variant[0].exact_integer_match,inside);
        if(inside)assert.equal(variant[0].integer_value,String(expected));
      }
    }
  }
});
test('repeated overflow updates do not imply exact progress or safe return to range',()=>{
  for(const [start,d] of [[MAX,1n],[MIN,-1n]]){
    const r=audit({initial:String(start),deltas:[d,d,-d,-d].map(String)});
    assert.equal(r.first_outside_int64,0);
    assert.equal(r.exact_final,String(start));
    assert.equal(r.all_steps_exact,false);
    assert.equal(r.loose[1].exact_integer_match,false);
    assert.equal(r.strict[0].exact_integer_match,false);
    assert.equal(r.loose[3].exact_integer_match,false);
  }
});
test('CLI status and invalid plans',()=>{
  const root=mkdtempSync(join(tmpdir(),'transition-'));
  try{
    const p=join(root,'plan.json');
    for(const [value,exit] of [
      [['9007199254740993','1','-1'],0],
      [[String(MAX),'1','-1'],1],
      [[1,'1'],2],
      [['0','01'],2],
      [{initial:'0',deltas:['1']},2],
    ]){
      writeFileSync(p,JSON.stringify(value));
      const result=spawnSync(process.execPath,['sqlite-integer-transition-audit.mjs',p],{encoding:'utf8'});
      assert.equal(result.status,exit,result.stderr);
    }
  }finally{rmSync(root,{recursive:true,force:true});}
});
