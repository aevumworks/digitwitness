import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {Int64,makeData,makeVector,Vector} from 'apache-arrow';
import {copyInt64Column,nullableDecimalStrings} from '../../arrow_int64_exact.mjs';
const actualVersion=JSON.parse(readFileSync(new URL('./package.json',import.meta.resolve('apache-arrow')),'utf8')).version;
assert.equal(actualVersion,'21.2.0');
const raw=Array.from({length:40},(_,i)=>[9007199254740993n,7n,0n,-(1n<<63n),(1n<<63n)-1n,123n][i%6]);
const valid=raw.map((_,i)=>i%4!==1);
const bitmap=new Uint8Array(5);
valid.forEach((v,i)=>{if(v)bitmap[i>>3]|=1<<(i&7)});
function source(allValid=false){
 return makeVector(makeData({type:new Int64(),data:BigInt64Array.from(raw),length:raw.length,nullCount:allValid?0:valid.filter(v=>!v).length,nullBitmap:allValid?undefined:bitmap.slice()}));
}
let layouts=0,rawNotExact=0,safeMismatches=0,allValidRawMismatches=0;
for(const allValid of [false,true])for(let offset=0;offset<8;offset++)for(let len=1;len<=24;len++){
 const expected=raw.slice(offset,offset+len).map((x,i)=>allValid||valid[offset+i]?x.toString():null);
 for(let split=0;split<len;split++){
  const base=source(allValid).slice(offset,offset+len);
  const vector=split?new Vector([...base.slice(0,split).data,...base.slice(split).data]):base;
  const actual=[...vector].map(x=>x===null?null:x.toString());
  assert.deepEqual(actual,expected,'native fixture must preserve expected logical values');
  const naive=Array.from(vector.toArray(),x=>x.toString());
  const mismatch=JSON.stringify(naive)!==JSON.stringify(expected);
  if(allValid)allValidRawMismatches+=mismatch;
  else rawNotExact+=mismatch;
  const c=copyInt64Column(vector);const result=nullableDecimalStrings(c);
  safeMismatches+=JSON.stringify(result)!==JSON.stringify(expected);
  c.values[0]=123n;c.validity.fill(0);
  assert.deepEqual([...vector].map(x=>x===null?null:x.toString()),expected);
  layouts++;
 }
}
function small(){return makeVector(makeData({type:new Int64(),data:BigInt64Array.of(9007199254740993n,7n,0n),length:3,nullCount:1,nullBitmap:Uint8Array.of(0b101)}))}
let single=small(),two=new Vector([...small().slice(0,1).data,...small().slice(1).data]);
const logical=[...single].map(x=>x===null?null:x.toString()),singleRaw=Array.from(single.toArray(),String),twoRaw=Array.from(two.toArray(),String);
const oneArray=single.toArray();oneArray[0]=4n;const singleAliases=single.get(0)===4n;
const multiArray=two.toArray();multiArray[0]=4n;const multiAliases=two.get(0)===4n;
assert.equal(safeMismatches,0);assert.equal(allValidRawMismatches,0);assert.ok(rawNotExact>0);
assert.deepEqual(logical,['9007199254740993',null,'0']);assert.deepEqual(singleRaw,['9007199254740993','7','0']);assert.deepEqual(twoRaw,singleRaw);
assert.equal(singleAliases,true);assert.equal(multiAliases,false);
console.log(JSON.stringify({apache_arrow:actualVersion,layouts,nullable_layouts:layouts/2,raw_not_exact:rawNotExact,all_valid_raw_mismatches:allValidRawMismatches,safe_mismatches:safeMismatches,logical,single_raw:singleRaw,two_raw:twoRaw,single_aliases:singleAliases,multi_aliases:multiAliases,copy_isolation_all_layouts:true},null,2));
