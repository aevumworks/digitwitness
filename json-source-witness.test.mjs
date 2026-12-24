import {test} from 'node:test';
import assert from 'node:assert/strict';
import {captureFields} from './json-source-witness.mjs';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

test('source witness locates Number precision loss before formatting',()=>{
  const rows = captureFields('{"count":9007199254740993,"amount":0.1234567890123456789,"safe":42}', ['count','amount','safe']);
  assert.deepEqual(rows.map(r=>r.parsedNumber.first),['input_coercion','input_coercion','insufficient_evidence']);
  assert.deepEqual(rows.map(r=>r.sourceString.first),Array(3).fill('insufficient_evidence'));
  assert.equal(rows[0].source,'9007199254740993');
  assert.equal(rows[0].sourceString.missing,'visible');
  assert.equal(rows[1].sourceString.expected,'0.1234567890123456789');
});

test('negative zero, trailing zeros and duplicate-member policy are explicit',()=>{
  const rows = captureFields('{"x":0,"x":-0,"y":1.2300}',['x','y']);
  assert.equal(rows[0].source,'-0');
  assert.equal(rows[0].parsedNumber.observedArgument.text,'-0');
  assert.equal(rows[1].source,'1.2300');
  assert.equal(rows[1].sourceString.expected,'1.23');
});

test('reject missing, nonnumeric, unsupported and nested-only fields',()=>{
  for(const [raw,fields] of [
    ['{"x":"1"}',['x']], ['{"x":true}',['x']], ['{"x":null}',['x']],
    ['{"x":{"source":"1","value":1}}',['x']], ['{"obj":{"x":1}}',['x']],
    ['{"x":1e3}',['x']], ['{"x":1e400}',['x']], ['[1]',['0']], ['1',['']],
    ['{"x":0.123456789012345678901}',['x']], ['{"x":1}', ['x','x']],
  ]) assert.throws(()=>captureFields(raw,fields));
});

test('CLI with sample JSON emits same observation and fails closed',()=>{
  const program=fileURLToPath(new URL('./json-source-witness.mjs',import.meta.url));
  const example=fileURLToPath(new URL('./examples/raw-numbers.json',import.meta.url));
  const run=spawnSync(process.execPath,[program,example,'count','amount'],{encoding:'utf8'});
  assert.equal(run.status,0,run.stderr);
  assert.equal(JSON.parse(run.stdout).fields[0].parsedNumber.first,'input_coercion');
  const bad=spawnSync(process.execPath,[program,example,'missing'],{encoding:'utf8'});
  assert.equal(bad.status,2); assert.equal(bad.stdout,'');
});
