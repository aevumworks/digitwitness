import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
import {audit,bounds,MIN,MAX} from './sqlite-integer-sum-audit.mjs';

test('native SQLite exact final sum can overflow depending on order',()=>{
  for(const [list,overflow,expected,totalExact] of [
    [[MAX,1n,-1n],true,MAX,false],[[MAX,-1n,1n],false,MAX,false],
    [[MIN,-1n,1n],true,MIN,true],[[MIN,1n,-1n],false,MIN,true],
    [[9007199254740993n,1n,-1n],false,9007199254740993n,false],
  ]){
    const r=audit(list.map(String));
    assert.equal(r.final_fits_int64,true);
    assert.equal(r.native_sum_overflow,overflow);
    assert.equal(r.native_sum_matches,!overflow);
    assert.equal(r.exact_sum,String(expected));
    assert.equal(r.prefix_oracle_agrees,true);
    assert.equal(r.native_total_matches,totalExact);
  }
});
test('exact all-order condition agrees with independent prefix enumeration',()=>{
  const pool=[MIN,MIN+1n,-1n,0n,1n,MAX-1n,MAX];
  for(const a of pool) for(const b of pool) for(const c of pool){
    const permutations=[[a,b,c],[a,c,b],[b,a,c],[b,c,a],[c,a,b],[c,b,a]];
    const safe=permutations.every(xs=>{
      let sum=0n;
      return xs.every(v=>{sum+=v;return sum>=MIN&&sum<=MAX;});
    });
    assert.equal(bounds([a,b,c]).allOrdersSafe,safe);
  }
  const safe=audit(['5','-3','2']);
  assert.equal(safe.all_orders_fit_int64,true);
  assert.equal(safe.native_sum_matches,true);
  for(const bad of [[],[1],['+1'],['01'],['-0'],['1e3'],['9223372036854775808']])
    assert.throws(()=>audit(bad));
});

test('CLI distinguishes a safe order-independent sum, ordering risk and invalid input',()=>{
  const root=mkdtempSync(join(tmpdir(),'sum-audit-'));
  try{
    const p=join(root,'values.json');
    for(const [data,exit] of [[['7','-2'],0],[[String(MAX),'-1','1'],1],[[1],2]]){
      writeFileSync(p,JSON.stringify(data));
      const r=spawnSync(process.execPath,['sqlite-integer-sum-audit.mjs',p],{encoding:'utf8'});
      assert.equal(r.status,exit,r.stderr);
      if(exit===1){
        const v=JSON.parse(r.stdout);
        assert.equal(v.native_sum_matches,true);
        assert.equal(v.all_orders_fit_int64,false);
      }
    }
  }finally{rmSync(root,{recursive:true,force:true});}
});
