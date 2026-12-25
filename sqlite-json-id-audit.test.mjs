import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync,writeFileSync,readFileSync,rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { audit } from './sqlite-json-id-audit.mjs';

test('actual SQLite distinguishes source duplicates, new collisions, and noncolliding loss',()=>{
  const r=audit('42\n42\n9223372036854775808\n9223372036854775809\n18446744073709551615\n');
  assert.equal(r.rows,5);assert.equal(r.exact_distinct_integer_ids,4);assert.equal(r.source_duplicate_rows,1);
  assert.equal(r.sql_scalar_distinct_ids,3);assert.equal(r.distinct_id_loss,1);
  assert.deepEqual(r.changed_integer_row_indices,[3,4]);
  assert.deepEqual(r.new_collision_row_indices,[[2,3]]);assert.deepEqual(r.real_row_indices,[2,3,4]);
});

test('actual CLI returns strict identity result without raw identifiers',()=>{
  const root=mkdtempSync(join(tmpdir(),'sqlite-id-audit-'));const path=join(root,'ids.txt');
  try {
    for (const [data,code] of [['42\r\n9007199254740993\r\n9223372036854775808\r\n',0],
      ['42\n18446744073709551615',1],['01\n',2],['-0',2],['1e2',2],['1\n\n',2]]) {
      writeFileSync(path,data);const r=spawnSync(process.execPath,['sqlite-json-id-audit.mjs',path],{encoding:'utf8'});
      assert.equal(r.status,code,r.stderr);assert.equal(readFileSync(path,'utf8'),data);
      if(code!==2){assert.ok(!r.stdout.includes('18446744073709551615'));assert.ok(!r.stdout.includes('9007199254740993'));}
    }
  } finally {rmSync(root,{recursive:true,force:true});}
});

test('10,000 actual SQLite rows agree with independent integer/REAL boundary oracle',()=>{
  const values=Array.from({length:10000},(_,i)=>2n**63n+BigInt(i-5000));
  const r=audit(values.join('\n'));
  const oracle=values.map(v=>v<2n**63n?v:BigInt(Number(v)));
  assert.equal(r.sql_scalar_distinct_ids,new Set(oracle).size);
  assert.deepEqual(r.changed_integer_row_indices,oracle.flatMap((v,i)=>v===values[i]?[]:[i]));
  assert.equal(r.distinct_id_loss,4997);assert.equal(r.changed_integer_row_indices.length,4997);
});
