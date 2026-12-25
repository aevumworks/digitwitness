// Local audit of an independently approved plain decimal ID list.
import { readFileSync, statSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { replay } from './sqlite-json-scalar-replay.mjs';

const MAX_BYTES=500000;
export function audit(source) {
  if (typeof source!=='string' || Buffer.byteLength(source,'utf8')>MAX_BYTES)
    throw new Error('ID list exceeds review budget');
  const lines=source.split(/\r?\n/);
  if (lines.at(-1)==='') lines.pop();
  if (!lines.length || lines.length>10000 || lines.some(s=>!/^(?:0|-?[1-9][0-9]{0,39})$/.test(s)))
    throw new Error('expected one canonical plain integer per line, no header or blank row');
  const ids=lines.map(BigInt);
  const r=replay(ids);
  const distinct=new Set(ids).size;
  if (r.counts.token_distinct!==distinct) throw new Error('exact token control disagrees');
  const collisions=r.scalar_collision_row_indices.filter(group=>new Set(group.map(i=>ids[i])).size>1);
  return {sqlite:r.sqlite,rows:ids.length,exact_distinct_integer_ids:distinct,
    source_duplicate_rows:ids.length-distinct,sql_scalar_distinct_ids:r.counts.scalar_distinct,
    distinct_id_loss:distinct-r.counts.scalar_distinct,
    real_row_indices:r.rows.filter(x=>x.sql_kind==='real').map(x=>x.row),
    changed_integer_row_indices:r.scalar_changed,new_collision_row_indices:collisions};
}

function main(args) {
  try {
    if (args.length!==1) throw new Error('usage: node sqlite-json-id-audit.mjs IDS.txt');
    const stat=statSync(args[0]);
    if (!stat.isFile() || stat.size>MAX_BYTES) throw new Error('expected a small local ordinary file');
    const raw=readFileSync(args[0]);
    if(raw.length>MAX_BYTES) throw new Error('ID list exceeds review budget');
    const report=audit(new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw));
    console.log(JSON.stringify(report,null,2));
    return Number(report.distinct_id_loss>0 || report.changed_integer_row_indices.length>0);
  } catch (e) {
    console.error('Cannot audit ID list: '+e.message);
    return 2;
  }
}

if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) process.exitCode=main(process.argv.slice(2));
