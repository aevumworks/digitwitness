import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

test('actual pandas 2.2.3: a blank ID changes inference and a late cast cannot undo it', t => {
  const version = spawnSync('python3', ['-c', 'import pandas; print(pandas.__version__)'],
                            {encoding: 'utf8', timeout: 15000});
  if (version.error?.code === 'ENOENT' ||
      version.stderr?.includes("No module named 'pandas'"))
    return t.skip('optional Python/pandas unavailable');
  assert.equal(version.status, 0, version.stderr);
  if (version.stdout.trim() !== '2.2.3') return t.skip('replay pinned to pandas 2.2.3');
  const result = spawnSync('python3', [fileURLToPath(new URL('./pandas-nullable-id-replay.py', import.meta.url))],
                           {encoding: 'utf8', timeout: 15000});
  assert.equal(result.status, 0, result.stderr);
  const cases = JSON.parse(result.stdout).cases;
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
