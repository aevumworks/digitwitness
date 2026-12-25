// Native SQLite JSON extraction can coerce a lexical integer into SQL REAL.
// All data is authored, local and synthetic; this is not a general JSON parser.
import { DatabaseSync } from 'node:sqlite';
import { pathToFileURL } from 'node:url';

const values = [2n**53n-1n,2n**53n,2n**53n+1n,2n**63n-1n,2n**63n,2n**63n+1n,2n**64n-1n,-(2n**63n),-(2n**63n)-1n];

export function replay(source=values) {
  if (!Array.isArray(source) || !source.length || source.length>10000 ||
      source.some(v=>typeof v!=='bigint' || v.toString().replace(/^-/,'').length>40))
    throw new Error('expected up to 10000 exact integers of at most 40 digits');
  const db = new DatabaseSync(':memory:');
  try {
    db.exec('create table items(row_id integer primary key, doc text)');
    const put=db.prepare('insert into items values (?,?)');
    source.forEach((n,i)=>put.run(i,`{"id":${n}}`));
    const query=db.prepare(`select row_id,json_type(doc,'$.id') as json_kind,
      typeof(json_extract(doc,'$.id')) as sql_kind,json_extract(doc,'$.id') as scalar,
      doc -> '$.id' as token,doc ->> '$.id' as arrow_scalar from items order by row_id`);
    // Keep in-range signed 64-bit SQL INTEGERs exact at the JS boundary.
    query.setReadBigInts(true);
    const rows=query.all().map(r=>{
      const i=Number(r.row_id);
      if (r.scalar!==r.arrow_scalar || BigInt(r.token)!==source[i]) throw Error('control disagrees');
      return {row:i,json_kind:r.json_kind,sql_kind:r.sql_kind,
        expected:source[i].toString(),scalar_integer:BigInt(r.scalar).toString(),token:r.token,
        exact_scalar:BigInt(r.scalar)===source[i]};
    });
    const counts=db.prepare(`select count(*) as rows,count(distinct json_extract(doc,'$.id')) as scalar_distinct,
      count(distinct doc -> '$.id') as token_distinct from items`).get();
    const collisions=db.prepare(`select group_concat(row_id,',') as ids from items group by json_extract(doc,'$.id')
      having count(*)>1 order by min(row_id)`).all().map(r=>r.ids.split(',').map(Number).sort((a,b)=>a-b));
    return {sqlite:db.prepare('select sqlite_version() as v').get().v,rows,counts,
      scalar_changed:rows.filter(r=>!r.exact_scalar).map(r=>r.row),scalar_collision_row_indices:collisions};
  } finally { db.close(); }
}

if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) {
  console.log(JSON.stringify(replay(),null,2));
}
