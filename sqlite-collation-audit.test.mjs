import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {audit,FIXTURE} from './sqlite-collation-audit.mjs';

test('native exact text storage does not ensure one-to-one identifier join',()=>{
  const expected={BINARY:[16,16,0,[]],NOCASE:[13,28,12,[[0,1,2,3]]],
    RTRIM:[14,22,6,[[4,5,6]]]};
  for(const p of Object.keys(expected)){
    const r=audit(FIXTURE,p);
    assert.equal(r.exact_text_rows,16);
    assert.deepEqual([r.distinct_under_collation,r.join_rows,r.cross_identity_join_rows,r.alias_index_groups],expected[p]);
    assert.equal(r.matches,p==='BINARY');
  }
});

test('independent finite literal equality oracle across every nonempty subset',()=>{
  // Only the chosen ASCII case and trailing ASCII space policies; no
  // Unicode normalization or general text-case folding.
  const fixture=['A','a','A ','a ','a\t','Ä','ä','é','e\u0301'];
  const policies={BINARY:s=>s,NOCASE:s=>s.replace(/[A-Z]/g,x=>x.toLowerCase()),
    RTRIM:s=>s.replace(/ +$/,'')};
  for(let bits=1;bits<(1<<fixture.length);bits++){
    const ids=fixture.filter((_,i)=>bits&(1<<i));
    for(const [p,key] of Object.entries(policies)){
      const keys=ids.map(key);
      let cross=0;
      for(let i=0;i<keys.length;i++)for(let j=0;j<keys.length;j++)if(i!==j&&keys[i]===keys[j])cross++;
      const r=audit(ids,p);
      assert.equal(r.join_rows,ids.length+cross);
      assert.equal(r.cross_identity_join_rows,cross);
      assert.equal(r.distinct_under_collation,new Set(keys).size);
      assert.equal(r.matches,cross===0);
    }
  }
});

test('CLI rejects ambiguous input and emits indices without printing literal IDs',()=>{
  const dir=mkdtempSync(join(tmpdir(),'collation-'));
  try {
    const path=join(dir,'ids.json');
    writeFileSync(path,JSON.stringify(['PRIVATE-A','private-a']));
    for(const [policy,code] of [['BINARY',0],['NOCASE',1],['invalid',2]]){
      const p=spawnSync(process.execPath,['sqlite-collation-audit.mjs',path,policy],{encoding:'utf8'});
      assert.equal(p.status,code,p.stderr);
      assert.equal(p.stdout.includes('PRIVATE-A'),false);
    }
    for(const bad of [[],['x','x'],[''],['\uD800'],['a\0b'],[1]]){
      assert.throws(()=>audit(bad,'BINARY'));
    }
    writeFileSync(path,Buffer.from([0x5b,0x22,0xff,0x22,0x5d]));
    assert.equal(spawnSync(process.execPath,['sqlite-collation-audit.mjs',path,'BINARY']).status,2);
  } finally {rmSync(dir,{recursive:true,force:true});}
});
