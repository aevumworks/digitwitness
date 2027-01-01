// Core Node tests must actually run; only named optional integrations may skip.
import {spawnSync} from 'node:child_process';
import {readdirSync} from 'node:fs';
const cwd=new URL('./',import.meta.url);
const files=readdirSync(cwd).filter(n=>n.endsWith('.test.mjs')).sort();
// Each test file can spawn its own Node or Python processes. Bound the
// file-level fan-out, not the individual test deadlines or pass criteria.
const run=spawnSync(process.execPath,['--test','--test-concurrency=2','--test-reporter=tap',...files],{
  cwd,encoding:'utf8',timeout:120000,maxBuffer:16*1024*1024,
  env:{...process.env,DIGITWITNESS_PYTHON:process.env.DIGITWITNESS_PYTHON||'python3',
       DIGITWITNESS_OFFLINE:'1',PYTHONUTF8:'1'}
});
if(run.stdout)process.stdout.write(run.stdout);
if(run.stderr)process.stderr.write(run.stderr);
const output=String(run.stdout??'');
const counts=Object.fromEntries([...output.matchAll(/^# (tests|pass|fail|cancelled|skipped|todo) ([0-9]+)\r?$/gm)]
  .map(m=>[m[1],Number(m[2])]));
const skipped=[...output.matchAll(/^ok \d+ - (.*?) # SKIP(?: [^\r\n]*)?\r?$/gm)].map(m=>m[1]);
const allowed=new Set([
  'actual jq arithmetic and dedup: source-relative acceptance',
  'actual pinned pandas: a blank ID changes inference and a late cast cannot undo it',
  'actual pinned pandas: separately exact signed and unsigned partitions can round on concat',
  'actual SQLite-to-pandas: final nullable dtype does not prove exact input'
]);
if(run.error||run.status!==0||counts.tests<82||counts.pass!==counts.tests-counts.skipped||
   counts.fail!==0||counts.cancelled!==0||counts.todo!==0||skipped.length!==counts.skipped||
   skipped.some(n=>!allowed.has(n))||new Set(skipped).size!==skipped.length){
  console.error('OFFLINE_RECEIPT: unexpected failure or skip',
    JSON.stringify({status:run.status,signal:run.signal,error:run.error?.code??null,counts}));
  process.exitCode=1;
}else{
  console.log(JSON.stringify({tests:counts.tests,passed:counts.pass,optional_skipped:skipped}));
}
