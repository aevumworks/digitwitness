/** Measure installed yaml 2.x scalar-key projections into Map and plain objects. */
import { openSync, closeSync, readSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const MAX_BYTES=1024*1024, MAX_NODES=50000, MAX_DEPTH=32;
export async function loadPackage(folder) {
  const root=resolve(folder);
  const meta=JSON.parse(readFileSync(resolve(root,"package.json"),"utf8"));
  if(meta.name!=="yaml" || meta.version!=="2.8.2") throw Error("expected yaml 2.8.2");
  return {api:await import(pathToFileURL(resolve(root,"dist/index.js")).href),version:meta.version};
}
const scalarType=v=>v===null?"null":typeof v;
function keyString(v) {
  if(v===null)return "";
  if(typeof v==="number"&&!Number.isFinite(v))throw Error("nonfinite key");
  if(!["number","bigint","string","boolean"].includes(typeof v))throw Error("unsupported key");
  return String(v);
}
function countNative(value, mapMode) {
  if(Array.isArray(value))return value.reduce((n,v)=>n+countNative(v,mapMode),0);
  if(mapMode&&value instanceof Map)return value.size+[...value.values()].reduce((n,v)=>n+countNative(v,mapMode),0);
  if(!mapMode&&value!==null&&typeof value==="object")return Object.keys(value).length+Object.values(value).reduce((n,v)=>n+countNative(v,mapMode),0);
  return 0;
}
function projectedCount(value){
  if(Array.isArray(value))return value.reduce((n,v)=>n+projectedCount(v),0);
  if(value instanceof Map){
    const winners=new Map();
    for(const [k,v] of value)winners.set(keyString(k),v);
    return winners.size+[...winners.values()].reduce((n,v)=>n+projectedCount(v),0);
  }
  return 0;
}
export function review(text, pkg, {bigint=false}={}) {
  const {api:Y,version}=pkg;
  if(typeof text!=="string"||Buffer.byteLength(text)>MAX_BYTES)throw Error("byte limit");
  const lineCounter=new Y.LineCounter();
  const doc=Y.parseDocument(text,{version:"1.2",intAsBigInt:bigint,lineCounter});
  if(doc.errors.length||doc.warnings.length||!doc.contents||doc.directives?.yaml?.version!=="1.2")
    throw Error("parse error or unsupported YAML version");
  let nodes=0,sourceEntries=0;
  const findings=[],unsafeNumberKeys=[];
  function visit(node,depth){
    if(node===null)return;
    if(++nodes>MAX_NODES||depth>MAX_DEPTH||Y.isAlias(node)||node.anchor||node.tag)
      throw Error("alias, anchor, explicit tag, or budget outside scope");
    if(Y.isMap(node)){
      const groups=new Map();
      sourceEntries+=node.items.length;
      for(const pair of node.items){
        if(!Y.isScalar(pair.key))throw Error("unsupported complex key");
        const key=pair.key.value;
        if(key==="<<"&&pair.key.type==="PLAIN")throw Error("merge key outside scope");
        visit(pair.key,depth+1);visit(pair.value,depth+1);
        const k=keyString(key), position=lineCounter.linePos(pair.key.range[0]);
        if(!groups.has(k))groups.set(k,[]);
        const mark={line:position.line,column:position.col,type:scalarType(key)};
        groups.get(k).push(mark);
        if(typeof key==="number"&&Number.isInteger(key)&&!Number.isSafeInteger(key))unsafeNumberKeys.push(mark);
      }
      const collapsed=[...groups.values()].filter(g=>g.length>1);
      if(collapsed.length){
        const p=lineCounter.linePos(node.range[0]);
        findings.push({mapping_line:p.line,mapping_column:p.col,collision_groups:collapsed});
      }
    }else if(Y.isSeq(node)){
      for(const child of node.items)visit(child,depth+1);
    }else if(Y.isScalar(node)){
      if(node.value!==null&&!["number","bigint","string","boolean"].includes(typeof node.value))throw Error("unsupported scalar");
    }else throw Error("unsupported node");
  }
  visit(doc.contents,0);
  const map=doc.toJS({mapAsMap:true,maxAliasCount:0});
  const object=doc.toJS({mapAsMap:false,maxAliasCount:0});
  const retainedMap=countNative(map,true),retainedObject=countNative(object,false);
  if(retainedMap!==sourceEntries||retainedObject!==projectedCount(map))
    throw Error("native counts outside supported projection");
  return {scope:"installed_yaml_1_2_scalar_key_projection",yaml:version,integer_mode:bigint?"bigint":"number",
          matches:retainedMap===retainedObject&&unsafeNumberKeys.length===0,
          projection_matches:retainedMap===retainedObject,source_entries:sourceEntries,map_entries:retainedMap,
          object_entries:retainedObject,unsafe_number_keys:unsafeNumberKeys,findings};
}
function readBounded(path){
  const fd=openSync(path,"r");
  try{
    const bytes=Buffer.alloc(MAX_BYTES+1);
    let total=0;
    while(total<bytes.length){
      const n=readSync(fd,bytes,total,bytes.length-total,null);
      if(!n)break;
      total+=n;
    }
    if(total>MAX_BYTES)throw Error("byte limit");
    return new TextDecoder("utf-8",{fatal:true}).decode(bytes.subarray(0,total));
  }finally{closeSync(fd);}
}
async function main(){
  const args=process.argv.slice(2);
  if(args.length<2||args.length>3||(args.length===3&&args[2]!=="--bigint")){
    console.error("usage: node yaml_js_projection_receipt.mjs YAML_PACKAGE_DIR FILE [--bigint]");
    process.exitCode=2;return;
  }
  try{
    const r=review(readBounded(args[1]),await loadPackage(args[0]),{bigint:args[2]==="--bigint"});
    console.log(JSON.stringify(r,null,2));process.exitCode=r.matches?0:1;
  }catch{console.error("review unavailable for this document");process.exitCode=2;}
}
if(process.argv[1]&&import.meta.url===pathToFileURL(resolve(process.argv[1])).href)await main();
