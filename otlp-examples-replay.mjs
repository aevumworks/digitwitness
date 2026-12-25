/** Offline replay of only three pinned public OTLP teaching examples. */
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {witness} from './timestamp-delta-witness.mjs';

const fixtures=[
  ['trace','41130ff1aa0d7379812a2c7d7f89bbf80d72fe21'],
  ['logs','3fd7716290c18a0bb44a9073c96c749b7f5fd7d1'],
  ['metrics','36e0767d979c0aa02c74df333fd835fee68cac8c'],
];
const keys=new Set(['timeUnixNano','startTimeUnixNano','endTimeUnixNano','observedTimeUnixNano']);
const all=[], original=[];
if(process.argv.length!==5) throw new Error('give trace.json logs.json metrics.json in order');
for(const [i,[name,expected]] of fixtures.entries()){
  const bytes=readFileSync(process.argv[i+2]);
  const hash=createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex');
  if(hash!==expected) throw new Error('unexpected public fixture bytes: '+name);
  const values=[];
  function walk(x){
    if(x&&typeof x==='object') for(const [k,v] of Object.entries(x)){
      if(keys.has(k)) values.push(v);
      walk(v);
    }
  }
  walk(JSON.parse(bytes));
  all.push(...values);
  const r=witness(values);
  original.push({name,git_blob:hash,timestamps:r.timestamps,exact:r.exactIntegerTimestamps});
}
// A deliberately synthetic consecutive series around the actual trace start.
// These are not timestamps from the public file, nor measured service latency.
const anchor=BigInt(all[0]);
const stress=Array.from({length:513},(_,i)=>String(anchor+BigInt(i-256)));
const r=witness(stress);
console.log(JSON.stringify({node:process.version,original,
    synthetic_nearby_timestamps:{...r,changedTimestampPositions:r.changedTimestampPositions.length}},null,2));
