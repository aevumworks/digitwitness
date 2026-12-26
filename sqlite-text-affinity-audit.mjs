// Test lexical identifier preservation in a disposable SQLite database.
import { DatabaseSync } from 'node:sqlite';
import { readFileSync, statSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const MAX_BYTES=500000;
const TYPES=new Map([['TEXT','TEXT'],['NUMERIC','NUMERIC'],['INTEGER','INTEGER'],
  ['REAL','REAL'],['ANY','ANY'],['STRICT_ANY','ANY']]);
export const FIXTURE=['000123','123','+00123','1e3','1000','9007199254740993',
  '9223372036854775808','9223372036854775809',' 123 ','0x10','１２３','001-A'];

export function audit(ids, policy) {
  if (!Array.isArray(ids) || ids.length<1 || ids.length>10000 ||
      ids.some(x=>typeof x!=='string' || !x.length || x.length>256 ||
        x.includes('\0') || !x.isWellFormed()) ||
      Buffer.byteLength(JSON.stringify(ids),'utf8')>MAX_BYTES)
    throw new Error('expected a bounded nonempty JSON array of literal ID strings');
  if (!TYPES.has(policy)) throw new Error('unsupported affinity policy');
  const db=new DatabaseSync(':memory:');
  try {
    const type=TYPES.get(policy);
    db.exec(policy==='STRICT_ANY' ? 'CREATE TABLE t (ord INTEGER PRIMARY KEY, v ANY) STRICT'
      : 'CREATE TABLE t (ord INTEGER PRIMARY KEY, v '+type+')');
    const insert=db.prepare('INSERT INTO t(ord,v) VALUES (?,?)');
    db.exec('BEGIN');
    ids.forEach((id,i)=>insert.run(i,id));
    db.exec('COMMIT');
    const rows=db.prepare('SELECT ord,typeof(v) AS kind,CAST(v AS TEXT) AS spelling FROM t ORDER BY ord').all();
    const unique=db.prepare('SELECT count(DISTINCT v) AS n FROM t').get().n;
    const groups=db.prepare('SELECT group_concat(ord) AS indices FROM t GROUP BY v HAVING count(*)>1').all()
      .map(r=>r.indices.split(',').map(Number).sort((a,b)=>a-b))
      .filter(group=>new Set(group.map(i=>ids[i])).size>1).sort((a,b)=>a[0]-b[0]);
    const nonText=rows.filter(r=>r.kind!=='text').map(r=>r.ord);
    const spellingChanged=rows.filter(r=>r.spelling!==ids[r.ord]).map(r=>r.ord);
    const exactDistinct=new Set(ids).size;
    return {policy,sqlite:db.prepare('SELECT sqlite_version() AS v').get().v,
      rows:ids.length,source_distinct:exactDistinct,stored_distinct:unique,
      exact_text_rows:rows.filter(r=>r.kind==='text' && r.spelling===ids[r.ord]).length,
      non_text_row_indices:nonText,changed_spelling_row_indices:spellingChanged,
      new_collision_row_indices:groups,
      matches:nonText.length===0 && spellingChanged.length===0 && unique===exactDistinct};
  } finally { db.close(); }
}

function main(args) {
  try {
    if (args.length===1 && args[0]==='--demo') {
      console.log(JSON.stringify([...TYPES.keys()].map(type=>audit(FIXTURE,type)),null,2));
      return 0;
    }
    if (args.length!==2) throw new Error('usage: node sqlite-text-affinity-audit.mjs IDS.json TEXT|NUMERIC|INTEGER|REAL|ANY|STRICT_ANY');
    const st=statSync(args[0]);
    if (!st.isFile() || st.size>MAX_BYTES) throw new Error('expected small local file');
    const bytes=readFileSync(args[0]);
    if (bytes.length>MAX_BYTES) throw new Error('input exceeds review budget');
    const ids=JSON.parse(new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(bytes));
    const result=audit(ids,args[1]);
    console.log(JSON.stringify(result,null,2));
    return result.matches?0:1;
  } catch (e) { console.error('Cannot audit lexical IDs: '+e.message); return 2; }
}
if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href)
  process.exitCode=main(process.argv.slice(2));
