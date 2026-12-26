import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync,writeFileSync,rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { audit,FIXTURE } from './sqlite-text-affinity-audit.mjs';

test('actual SQLite affinity changes storage and lexical identity',()=>{
  for (const policy of ['TEXT','STRICT_ANY']) {
    const r=audit(FIXTURE,policy);
    assert.equal(r.matches,true); assert.equal(r.exact_text_rows,12);
    assert.equal(r.stored_distinct,12);
  }
  for (const policy of ['NUMERIC','INTEGER','REAL','ANY']) {
    const r=audit(FIXTURE,policy);
    assert.equal(r.matches,false); assert.equal(r.exact_text_rows,3);
    assert.equal(r.stored_distinct,7);
    assert.deepEqual(r.new_collision_row_indices,[[0,1,2,8],[3,4],[6,7]]);
    assert.equal(r.non_text_row_indices.length,9);
  }
});

test('duplicate source strings are not new collisions; spelling and type both count',()=>{
  assert.equal(audit(['0007','0007'],'TEXT').matches,true);
  const r=audit(['7','7'],'NUMERIC');
  assert.equal(r.matches,false); assert.deepEqual(r.changed_spelling_row_indices,[]);
  assert.deepEqual(r.new_collision_row_indices,[]);
  for(const bad of [[],[1],[''],['a\0b'],['\ud800'],['x'.repeat(257)]])
    assert.throws(()=>audit(bad,'TEXT'));
  assert.throws(()=>audit(['ok'],'BLOB'));
});

test('CLI exit and output avoid printing input values',()=>{
  const dir=mkdtempSync(join(tmpdir(),'affinity-'));
  try {
    const path=join(dir,'ids.json');
    writeFileSync(path,JSON.stringify(['000123','123','PRIVATE-TEXT']));
    for (const [type,code] of [['TEXT',0],['NUMERIC',1]]) {
      const p=spawnSync(process.execPath,['sqlite-text-affinity-audit.mjs',path,type],{encoding:'utf8'});
      assert.equal(p.status,code,p.stderr); assert.equal(p.stdout.includes('PRIVATE-TEXT'),false);
      assert.equal(JSON.parse(p.stdout).matches,code===0);
    }
    writeFileSync(path,Buffer.from([0x5b,0x22,0xff,0x22,0x5d]));
    assert.equal(spawnSync(process.execPath,['sqlite-text-affinity-audit.mjs',path,'TEXT']).status,2);
  } finally { rmSync(dir,{recursive:true,force:true}); }
});
