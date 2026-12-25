import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

test('actual SQLite-to-pandas: final nullable dtype does not prove exact input',t=>{
  const version=spawnSync('python3',['-c','import pandas; print(pandas.__version__)'],{encoding:'utf8',timeout:15000});
  if(version.error?.code==='ENOENT'||version.stderr?.includes("No module named 'pandas'"))
    return t.skip('optional Python/pandas unavailable');
  assert.equal(version.status,0,version.stderr);
  if(!['2.2.3','3.1.2'].includes(version.stdout.trim()))return t.skip('replay pinned to observed pandas versions');
  const result=spawnSync('python3',[fileURLToPath(new URL('./pandas-sql-id-replay.py',import.meta.url))],{encoding:'utf8',timeout:15000});
  assert.equal(result.status,0,result.stderr);
  const {cases}=JSON.parse(result.stdout);
  for(const name of ['default_full','default_in_two_chunks','explicit_Int64_full','no_float_coercion_full','no_float_coercion_Int64','explicit_string_full']){
    assert.deepEqual(cases[name].changed_labels,['b']);
    assert.deepEqual(cases[name].changed_csv_labels,['b']);
    assert.equal(cases[name].distinct_nonmissing,2);
  }
  assert.equal(cases.explicit_Int64_full.dtype,'Int64');
  assert.deepEqual(cases.default_in_two_chunks.chunk_observations.map(c=>c.changed_labels),[[],[]]);
  assert.deepEqual(cases.default_in_two_chunks.chunk_observations.map(c=>c.dtype),['int64','float64']);
  for(const name of ['explicit_Int64_in_two_chunks','nullable_backend_full','nullable_backend_in_two_chunks','nullable_backend_with_dtype','sql_text_projection',
      ...(cases.arrow_backend_full?['arrow_backend_full']:[])]){
    assert.deepEqual(cases[name].changed_labels,[]);
    assert.deepEqual(cases[name].changed_csv_labels,[]);
    assert.equal(cases[name].distinct_nonmissing,3);
  }
});
