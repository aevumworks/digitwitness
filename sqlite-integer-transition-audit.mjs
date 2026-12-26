// Check explicit signed-integer updates using exact BigInt and isolated native SQLite.
import {DatabaseSync} from 'node:sqlite';
import {readFileSync,statSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {MIN,MAX} from './sqlite-integer-sum-audit.mjs';

function integer(s) {
  if(typeof s!=='string'||s.length>20||! /^(?:0|-?[1-9][0-9]*)$/.test(s))
    throw new Error('expected canonical signed integer string');
  const n=BigInt(s);
  if(n<MIN||n>MAX)throw new Error('input outside signed 64-bit range');
  return n;
}
function observed(row) {
  const value=typeof row.value==='bigint' ? row.value :
    Number.isFinite(row.value)&&Number.isInteger(row.value) ? BigInt(row.value) : null;
  return {storage:row.storage,integer_value:value===null?null:String(value)};
}
function transitions(db,initial,deltas,strict) {
  db.exec('DROP TABLE IF EXISTS t; CREATE TABLE t(v INTEGER NOT NULL)'+(strict?' STRICT':''));
  db.prepare('INSERT INTO t VALUES (?)').run(initial);
  const read=db.prepare('SELECT v AS value,typeof(v) AS storage FROM t');
  read.setReadBigInts(true);
  const update=db.prepare('UPDATE t SET v=v+?');
  let expected=initial;const rows=[];
  for(const [index,delta] of deltas.entries()){
    expected+=delta;
    let changes;
    try{changes=Number(update.run(delta).changes);}
    catch(e){
      if(e.code!=='ERR_SQLITE_ERROR'||e.errcode!==3091)throw e;
      rows.push({index,expected:String(expected),accepted:false,changes:null,...observed(read.get()),exact_integer_match:false});
      break;
    }
    const actual=observed(read.get());
    const exact_integer_match=actual.storage==='integer'&&actual.integer_value===String(expected);
    rows.push({index,expected:String(expected),accepted:true,changes,...actual,exact_integer_match});
  }
  return rows;
}
export function audit(input) {
  if(!input||Array.isArray(input)||Object.keys(input).sort().join(',')!=='deltas,initial'||
     !Array.isArray(input.deltas)||input.deltas.length<1||input.deltas.length>1000)
    throw new Error('expected initial and 1..1000 ordered deltas');
  const initial=integer(input.initial),deltas=input.deltas.map(integer);
  let exact=initial,firstOutside=null;
  for(const [index,delta] of deltas.entries()){
    exact+=delta;
    if(firstOutside===null&&(exact<MIN||exact>MAX))firstOutside=index;
  }
  const db=new DatabaseSync(':memory:');
  try{
    const loose=transitions(db,initial,deltas,false),strict=transitions(db,initial,deltas,true);
    const safe=rows=>rows.length===deltas.length&&rows.every(r=>r.accepted&&r.changes===1&&r.exact_integer_match);
    return {sqlite:db.prepare('SELECT sqlite_version() AS v').get().v,steps:deltas.length,
      first_outside_int64:firstOutside,exact_final:String(exact),loose,strict,
      all_steps_exact:firstOutside===null&&safe(loose)&&safe(strict)};
  }finally{db.close();}
}
function main(args){
  try{
    if(args.length!==1)throw new Error('usage: node sqlite-integer-transition-audit.mjs PLAN.json');
    const p=args[0],s=statSync(p);
    if(!s.isFile()||s.size>100000)throw new Error('expected small local JSON file');
    const bytes=readFileSync(p);
    if(bytes.length>100000)throw new Error('input exceeds review budget');
    const plan=JSON.parse(new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(bytes));
    if(!Array.isArray(plan)||plan.length<2||plan.length>1001)throw new Error('expected initial integer followed by ordered deltas');
    const report=audit({initial:plan[0],deltas:plan.slice(1)});
    console.log(JSON.stringify(report,null,2));return report.all_steps_exact?0:1;
  }catch(e){console.error('Cannot audit integer transitions: '+e.message);return 2;}
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)
  process.exitCode=main(process.argv.slice(2));
