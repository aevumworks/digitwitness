import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {readFileSync} from 'node:fs';

const cwd = new URL('.', import.meta.url);
const sample = 'examples/rounded-integer.json';
const json = readFileSync(new URL(sample, cwd), 'utf8');
function run(args, input = '') {
  const result = spawnSync(process.execPath, ['diagnose-cli.mjs', ...args],
                   {cwd, input, encoding: 'utf8', timeout: 5000});
  assert.ifError(result.error);
  return result;
}

test('README file example and stdin report the same first divergence', () => {
  const result = run([sample]);
  assert.equal(result.status, 0, result.stderr);
  assert.equal(JSON.parse(result.stdout).first, 'input_coercion');
  for (const args of [[], ['-']]) {
    const piped = run(args, '\uFEFF' + json);
    assert.equal(piped.status, 0, piped.stderr);
    assert.equal(piped.stdout, result.stdout);
  }
});

test('help does not parse stdin; bad inputs do not emit a diagnostic report', () => {
  const help = run(['--help'], 'not JSON');
  assert.equal(help.status, 0);
  assert.match(help.stdout, /Usage:/);
  for (const args of [[], ['--unknown'], [sample, sample], ['no-such-file.json']]) {
    const result = run(args);
    assert.equal(result.status, 2);
    assert.equal(result.stdout, '');
    assert.ok(result.stderr);
  }
});
