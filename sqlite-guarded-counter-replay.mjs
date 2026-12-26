// Actual SQLite guard matrix against independent BigInt arithmetic.
import {DatabaseSync} from 'node:sqlite';
import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
import {MIN,MAX} from './sqlite-integer-sum-audit.mjs';

export const GUARD=readFileSync(new URL('./sqlite-guarded-counter.sql',import.meta.url),'utf8');
const POOL=[MIN,MIN+1n,-9007199254740993n,-1n,0n,1n,9007199254740993n,MAX-1n,MAX];
export function replay(){
  const db=new DatabaseSync(':memory:');
  let accepted=0,rejected=0,controls=0,checked=0;
  try{
    for(const mode of ['',' STRICT']){
      db.exec('DROP TABLE IF EXISTS t; CREATE TABLE t(id INTEGER PRIMARY KEY,v INTEGER NOT NULL)'+mode);
      const insert=db.prepare('INSERT INTO t VALUES(1,?)');
      const query=db.prepare('SELECT v AS value,typeof(v) AS storage FROM t');
      query.setReadBigInts(true);
      const guard=db.prepare(GUARD);guard.setReadBigInts(true);
      for(const start of POOL)for(const delta of POOL){
        db.exec('DELETE FROM t');insert.run(start);
        const intended=start+delta,safe=intended>=MIN&&intended<=MAX;
        const returned=guard.all({delta});
        const stored=query.get();
        assert.equal(returned.length,safe?1:0);
        assert.equal(stored.storage,'integer');
        assert.equal(stored.value,safe?intended:start);
        if(safe){assert.equal(returned[0].value,intended);accepted++;}
        else rejected++;
        checked++;
      }
      db.exec('DELETE FROM t');insert.run(10n);
      for(const delta of [1,0.5,'1',null]){
        assert.equal(guard.all({delta}).length,0,typeof delta);
        assert.equal(query.get().value,10n);controls++;
      }
      db.exec('DELETE FROM t');
      assert.equal(guard.all({delta:1n}).length,0);controls++;
      if(!mode){
        insert.run(1.5);
        assert.equal(guard.all({delta:1n}).length,0);
        assert.equal(query.get().value,1.5);controls++;
      }
    }
    return {sqlite:db.prepare('SELECT sqlite_version() AS v').get().v,
      cases:checked,accepted,rejected,other_controls:controls};
  }finally{db.close();}
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)
  console.log(JSON.stringify(replay(),null,2));
