import assert from "node:assert/strict";
import {readFileSync,writeFileSync,mkdtempSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {resolve,join} from "node:path";
import {spawnSync} from "node:child_process";
import {loadPackage,review} from "./yaml_js_projection_receipt.mjs";

const pkgRoot=resolve(process.argv[2]??"");
const pkg=await loadPackage(pkgRoot);
const cases={
  yaml12_boolean_control:["yes: a\non: b\ntrue: c\n1: d",false],
  boolean_to_string:['true: a\n"true": b',false],
  integer_to_string:['1: a\n"1": b',false],
  null_to_empty:['null: a\n"": b',false],
  nested_overwrite:['true: {a: 1,b: 2}\n"true": {c: 3}',false],
  quoted_control:['"a": x\n"b": y',false],
  unsafe_key:["9007199254740993: a",false],
  unsafe_key_bigint:["9007199254740993: a",true],
  adjacent_default:["9007199254740992: a\n9007199254740993: b",false],
  adjacent_bigint:["9007199254740992: a\n9007199254740993: b",true],
};
const observations={};
for(const [name,[source,bigint]] of Object.entries(cases)){
  try{
    const r=review(source,pkg,{bigint});
    observations[name]={matches:r.matches,projection_matches:r.projection_matches,source:r.source_entries,map:r.map_entries,
      object:r.object_entries,unsafe_number_keys:r.unsafe_number_keys.length,collision_groups:r.findings.reduce((n,f)=>n+f.collision_groups.length,0)};
  }catch(e){
    if(name!=="adjacent_default")throw e;
    const doc=pkg.api.parseDocument(source,{version:"1.2",intAsBigInt:false});
    assert.deepEqual(doc.errors.map(e=>e.code),["DUPLICATE_KEY"]);
    observations[name]={matches:null,status:"review_unavailable",parse_error:"DUPLICATE_KEY"};
  }
}
assert.equal(observations.yaml12_boolean_control.object,4);
assert.equal(observations.boolean_to_string.object,1);
assert.equal(observations.integer_to_string.object,1);
assert.equal(observations.null_to_empty.object,1);
assert.equal(observations.nested_overwrite.map,5);
assert.equal(observations.nested_overwrite.object,2);
assert.equal(observations.quoted_control.matches,true);
assert.equal(observations.unsafe_key.projection_matches,true);
assert.equal(observations.unsafe_key.matches,false);
assert.equal(observations.unsafe_key_bigint.matches,true);
assert.equal(observations.adjacent_bigint.map,2);
for(const invalid of ["x: &a 1\ny: *a","x: {<<: {a: 1}}","---\nx: a\n---\ny: b","{[a,b]: 1}","x: !foo bar",".nan: x","x: "+"[".repeat(33)+"0"+"]".repeat(33)]){
  assert.throws(()=>review(invalid,pkg));
}
const dir=mkdtempSync(join(tmpdir(),"yaml-projection-replay-"));
try{
  const file=join(dir,"fixture.yaml");
  writeFileSync(file,'true: hidden1\n"true": hidden2\n');
  const r=spawnSync(process.execPath,[resolve("yaml_js_projection_receipt.mjs"),pkgRoot,file],{encoding:"utf8"});
  assert.equal(r.status,1);
  assert.equal(JSON.parse(r.stdout).object_entries,1);
  assert(!r.stdout.includes("hidden1")&&!r.stdout.includes("hidden2"));
  writeFileSync(file,"x: &a 1\ny: *a");
  const bad=spawnSync(process.execPath,[resolve("yaml_js_projection_receipt.mjs"),pkgRoot,file],{encoding:"utf8"});
  assert.equal(bad.status,2);
  assert.equal(bad.stdout,"");
}finally{rmSync(dir,{recursive:true,force:true});}
const result={yaml:pkg.version,cases:observations,refusal_and_cli_controls:true};
if(process.argv[3]!=="--record"){
  assert.deepEqual(result,JSON.parse(readFileSync(new URL("./observed-yaml-js-projection.json",import.meta.url),"utf8")));
}
console.log(JSON.stringify(result,null,2));
