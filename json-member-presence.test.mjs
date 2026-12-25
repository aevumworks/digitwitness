import test from 'node:test';
import assert from 'node:assert/strict';
import { auditHandoff } from './json-id-handoff.mjs';
import { spawnSync } from 'node:child_process';

const reference = '[{"row":"A","id":9007199254740993}]';
const check = value => auditHandoff(reference, value, 'row', 'id');

test('rejects repeated identity fields and escaped equivalent spellings', () => {
  for (const candidate of [
    '[{"row":"A","id":9007199254740992,"id":9007199254740993}]',
    String.raw`[{"row":"A","id":9007199254740992,"\u0069d":9007199254740993}]`,
    '[{"row":"B","row":"A","id":9007199254740993}]',
  ]) assert.throws(() => check(candidate), /duplicate JSON member name/);
  assert.throws(() => auditHandoff('[{"row":"A","id":1,"id":2}]', reference, 'row', 'id'),
                /duplicate JSON member name/);
});

test('compares object names to independently decoded Python pairs', t => {
  const names = [
    '"id"', '"\\u0069d"', '"ID"', '"a b"', '"a\\u0020b"',
    '"引"', '"\\u5f15"', '"🦤"', '"\\ud83e\\udda4"',
    '"a\\u0301"', '"á"', '"a\\"b"', '"a\\\\b"', '"a:b"',
  ];
  const variants = [];
  for (const a of names) for (const b of names) {
    const obj = '{'+a+':1,'+b+':2}';
    variants.push('[{"row":"A","id":9007199254740993,"extra":'+obj+'}]');
    variants.push('[{"row":"A","id":9007199254740993,"extra":['+obj+',{'+a+':3}]}]');
  }
  const oracle = spawnSync('python3', ['-c', [
    'import json,sys',
    'def hook(pairs):',
    '    if len({k for k,v in pairs}) != len(pairs): raise ValueError("duplicate")',
    '    return dict(pairs)',
    'for line in json.load(sys.stdin):',
    '    try: json.loads(line, object_pairs_hook=hook); print(0)',
    '    except ValueError: print(1)',
  ].join('\n')], {input: JSON.stringify(variants), encoding:'utf8'});
  if (oracle.error?.code === 'ENOENT') return t.skip('Python oracle unavailable');
  assert.equal(oracle.status, 0, oracle.stderr);
  const expected = oracle.stdout.trim().split('\n').map(Number);
  assert.equal(expected.length, 392);
  let rejected=0;
  variants.forEach((candidate, i) => {
    if (expected[i]) {
      assert.throws(() => check(candidate), /duplicate JSON member name/);
      rejected++;
    } else assert.equal(check(candidate).matched, true);
  });
  console.log('independent oracle:', variants.length, 'cases;', rejected, 'duplicate cases');
});

test('same key in separate objects and string punctuation are not duplicates', () => {
  assert.equal(check(String.raw`[{"row":"A","id":9007199254740993,"meta":[{"id":"x"},{"id":"y","message":"{\"id\":1}"}]}]`).matched, true);
  assert.throws(() => check('[{"row":"A","id":1,}]'), SyntaxError);
});

