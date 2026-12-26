// Evaluate literal identifier equality under native SQLite collations in a disposable DB.
import {DatabaseSync} from 'node:sqlite';
import {readFileSync,statSync} from 'node:fs';
import {pathToFileURL} from 'node:url';

const POLICIES=['BINARY','NOCASE','RTRIM'];
export const FIXTURE=['Ab','aB','AB','ab','part','part ','part  ','Ä','ä',
  'é','e\u0301','１２','12',' x','x','x\t'];
const MAX_BYTES=500000;

export function audit(ids,policy) {
  if (!Array.isArray(ids)||ids.length<1||ids.length>1000||
      ids.some(x=>typeof x!=='string'||!x.length||x.length>256||x.includes('\0')||!x.isWellFormed())||
      new Set(ids).size!==ids.length||Buffer.byteLength(JSON.stringify(ids),'utf8')>MAX_BYTES)
    throw new Error('expected 1..1000 distinct bounded literal ID strings without NUL');
  if(!POLICIES.includes(policy))throw new Error('unsupported collation');
  const db=new DatabaseSync(':memory:');
  try {
    db.exec('CREATE TABLE l (pos INTEGER PRIMARY KEY, id TEXT NOT NULL); CREATE TABLE r (pos INTEGER PRIMARY KEY,id TEXT NOT NULL);');
    const left=db.prepare('INSERT INTO l VALUES(?,?)'),right=db.prepare('INSERT INTO r VALUES(?,?)');
    db.exec('BEGIN');
    ids.forEach((id,i)=>{left.run(i,id);right.run(i,id);});
    db.exec('COMMIT');
    const stored=db.prepare('SELECT id,typeof(id) AS kind FROM l ORDER BY pos').all();
    const exact=stored.filter((r,i)=>r.kind==='text'&&r.id===ids[i]).length;
    const distinct=db.prepare('SELECT count(DISTINCT id COLLATE '+policy+') AS n FROM l').get().n;
    const groups=db.prepare('SELECT group_concat(pos) AS positions FROM l GROUP BY id COLLATE '+policy+' HAVING count(*)>1').all()
      .map(r=>r.positions.split(',').map(Number).sort((a,b)=>a-b)).sort((a,b)=>a[0]-b[0]);
    const join=db.prepare('SELECT count(*) AS n FROM l JOIN r ON l.id COLLATE '+policy+'=r.id').get().n;
    const wrongJoin=db.prepare('SELECT count(*) AS n FROM l JOIN r ON l.id COLLATE '+policy+'=r.id WHERE l.pos!=r.pos').get().n;
    if (join!==ids.length+wrongJoin)throw new Error('unexpected join identity evidence');
    return {policy,sqlite:db.prepare('SELECT sqlite_version() AS v').get().v,rows:ids.length,
      exact_text_rows:exact,distinct_under_collation:distinct,join_rows:join,
      cross_identity_join_rows:wrongJoin,alias_index_groups:groups,
      matches:exact===ids.length&&distinct===ids.length&&wrongJoin===0};
  } finally {db.close();}
}

function main(args) {
  try {
    if(args.length===1&&args[0]==='--demo'){
      console.log(JSON.stringify(POLICIES.map(p=>audit(FIXTURE,p)),null,2));return 0;
    }
    if(args.length!==2)throw new Error('usage: node sqlite-collation-audit.mjs IDS.json BINARY|NOCASE|RTRIM');
    const st=statSync(args[0]);
    if(!st.isFile()||st.size>MAX_BYTES)throw new Error('expected small local file');
    const bytes=readFileSync(args[0]);
    if(bytes.length>MAX_BYTES)throw new Error('input exceeds review budget');
    const ids=JSON.parse(new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(bytes));
    const r=audit(ids,args[1]);
    console.log(JSON.stringify(r,null,2));return r.matches?0:1;
  } catch(e) {console.error('Cannot audit identifier collation: '+e.message);return 2;}
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)
  process.exitCode=main(process.argv.slice(2));
