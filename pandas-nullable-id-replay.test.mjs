import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

function pandasReplay(t, script) {
  const version = spawnSync('python3', ['-c', 'import pandas; print(pandas.__version__)'],
                            {encoding: 'utf8', timeout: 15000});
  if (version.error?.code === 'ENOENT' ||
      version.stderr?.includes("No module named 'pandas'"))
    return t.skip('optional Python/pandas unavailable');
  assert.equal(version.status, 0, version.stderr);
  if (!['2.2.3','3.0.0','3.1.2'].includes(version.stdout.trim()))
    return t.skip('replay pinned to observed pandas versions');
  const result = spawnSync('python3', [fileURLToPath(new URL(script, import.meta.url))],
                           {encoding: 'utf8', timeout: 15000});
  assert.equal(result.status, 0, result.stderr);
  return JSON.parse(result.stdout).cases;
}

test('actual pinned pandas: a blank ID changes inference and a late cast cannot undo it', t => {
  const cases = pandasReplay(t, './pandas-nullable-id-replay.py');
  if (!cases) return;
  assert.deepEqual(cases.complete_default, {
    rows: 3, dtype: 'int64', distinct_nonempty_ids: 3, missing_ids: 0, changed_labels: []
  });
  for (const [name, dtype] of [['nullable_default', 'float64'], ['late_nullable_integer', 'Int64']]) {
    assert.deepEqual(cases[name], {
      rows: 4, dtype, distinct_nonempty_ids: 2, missing_ids: 1, changed_labels: ['b', 'c']
    });
  }
  for (const [name, dtype] of [
    ['explicit_nullable_integer', 'Int64'], ['explicit_text', 'string'], ['nullable_backend', 'Int64']
  ]) {
    assert.deepEqual(cases[name], {
      rows: 4, dtype, distinct_nonempty_ids: 3, missing_ids: 1, changed_labels: []
    });
  }
});

test('actual pinned pandas: separately exact signed and unsigned partitions can round on concat', t => {
  const cases = pandasReplay(t, './pandas-signed-unsigned-replay.py');
  if (!cases) return;
  for (const [name,dtype] of [['mixed_native','float64'],['mixed_nullable','Float64'],['late_text','string']]) {
    assert.deepEqual(cases[name],{rows:4,dtype,distinct_ids:3,
      changed_in_memory:['b','c','d'],changed_in_csv:['b','c','d']});
  }
  for(const [name,dtype] of [['text_before','string'],['unsigned_before_positive_only','uint64'],
                            ['text_before_with_negative','string']]) {
    assert.deepEqual(cases[name],{rows:4,dtype,distinct_ids:4,changed_in_memory:[],changed_in_csv:[]});
  }
  assert.deepEqual(cases.unsigned_cast_with_negative,{rows:4,dtype:'uint64',distinct_ids:4,
    changed_in_memory:['a'],changed_in_csv:['a']});
});
