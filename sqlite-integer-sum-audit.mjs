// Audit explicit integer-only SQLite SUM order and exact BigInt reference.
import { DatabaseSync } from 'node:sqlite';
import { readFileSync, statSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

export const MIN=-(1n<<63n), MAX=(1n<<63n)-1n;
const MAX_BYTES=500000;
export function bounds(values) {
  let exact=0n, positive=0n, negative=0n, firstOverflow=null;
  values.forEach((x,i)=>{
    exact+=x;
    if(x>0n) positive+=x; else negative+=x;
    if(firstOverflow===null && (exact<MIN || exact>MAX)) firstOverflow=i;
  });
  return {exact,positive,negative,firstOverflow,
          allOrdersSafe: positive<=MAX && negative>=MIN};
}
export function audit(texts) {
  if(!Array.isArray(texts)||texts.length<1||texts.length>10000||
      texts.some(s=>typeof s!=='string'||s.length>20||! /^(?:0|-?[1-9][0-9]*)$/.test(s)))
    throw new Error('expected bounded array of canonical decimal signed-integer strings');
  const values=texts.map(s=>BigInt(s));
  if(values.some(x=>x<MIN||x>MAX)) throw new Error('input outside signed 64-bit integer range');
  const b=bounds(values);
  const db=new DatabaseSync(':memory:');
  try {
    db.exec('CREATE TABLE t (ord INTEGER PRIMARY KEY, v INTEGER NOT NULL) STRICT');
    const insert=db.prepare('INSERT INTO t(ord,v) VALUES (?,?)');
    db.exec('BEGIN');
    values.forEach((v,i)=>insert.run(i,v));
    db.exec('COMMIT');
    const stmt=db.prepare('SELECT sum(v ORDER BY ord) AS s FROM t');
    stmt.setReadBigInts(true);
    let actual=null, overflow=false;
    try { actual=stmt.get().s; }
    catch(e) { if(!/integer overflow/i.test(e.message)) throw e; overflow=true; }
    const total=db.prepare('SELECT total(v ORDER BY ord) AS t FROM t').get().t;
    const exactTotal=Number.isFinite(total)&&Number.isInteger(total)?BigInt(total):null;
    // Treat any disagreement with the mathematical integer-prefix oracle as a
    // failed audit, not as validation of an unfamiliar SQLite behavior.
    const prefixAgrees=overflow===(b.firstOverflow!==null) &&
      (overflow || actual===b.exact);
    return {sqlite:db.prepare('SELECT sqlite_version() AS v').get().v,rows:values.length,
      exact_sum:b.exact.toString(), positive_sum:b.positive.toString(), negative_sum:b.negative.toString(),
      final_fits_int64:b.exact>=MIN && b.exact<=MAX,
      first_overflow_row_index:b.firstOverflow, all_orders_fit_int64:b.allOrdersSafe,
      native_sum_overflow:overflow,native_sum:actual===null?null:actual.toString(),
      native_sum_matches:actual===b.exact&&!overflow,prefix_oracle_agrees:prefixAgrees,
      native_total_as_exact_integer:exactTotal===null?null:exactTotal.toString(),
      native_total_matches:exactTotal===b.exact};
  } finally {db.close();}
}

function main(args) {
  try {
    if(args.length!==1) throw new Error('usage: node sqlite-integer-sum-audit.mjs VALUES.json');
    const p=args[0], s=statSync(p);
    if(!s.isFile()||s.size>MAX_BYTES) throw new Error('expected small local JSON file');
    const bytes=readFileSync(p);
    if(bytes.length>MAX_BYTES) throw new Error('input exceeds review budget');
    const values=JSON.parse(new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(bytes));
    const report=audit(values);
    console.log(JSON.stringify(report,null,2));
    return report.prefix_oracle_agrees&&report.native_sum_matches&&report.all_orders_fit_int64?0:1;
  } catch(e) { console.error('Cannot audit integer sum: '+e.message);return 2; }
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)
  process.exitCode=main(process.argv.slice(2));
