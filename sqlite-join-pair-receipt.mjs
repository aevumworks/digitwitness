// Check a closed inner-join's literal left/right row identities, independent of SQL collation.
import {DatabaseSync} from "node:sqlite";
import {createHash} from "node:crypto";
import {closeSync,fstatSync,lstatSync,openSync,readSync} from "node:fs";
import {pathToFileURL} from "node:url";

const LIMIT=1_048_576, MAX_ROWS=4096;
const goodId=x=>typeof x==="string"&&x.length>0&&x.length<=256&&x.isWellFormed()&&!x.includes("\0");
function keys(rows){
    if(!Array.isArray(rows)||rows.length>MAX_ROWS)throw Error("pair inventory outside supported scope");
    return Array.from(rows,row=>{
        if(!Array.isArray(row)||row.length!==2||!goodId(row[0])||!goodId(row[1]))throw Error("expected literal left/right row identity");
        return JSON.stringify(row);
    });
}
export function comparePairs(approved,observed){
    const a=keys(approved),b=keys(observed);
    const expected=new Map(a.map((pair,i)=>[pair,i]));
    if(expected.size!==a.length)throw Error("approved pairs must be unique");
    const seen=new Set(),unexpected=[],duplicates=[];
    for(let i=0;i<b.length;i++){
        const pair=b[i];
        if(seen.has(pair))duplicates.push(i);
        else if(!expected.has(pair))unexpected.push(i);
        seen.add(pair);
    }
    const missing=a.flatMap((pair,i)=>seen.has(pair)?[]:[i]);
    return {matches:!(missing.length||unexpected.length||duplicates.length),
            approvedRows:a.length,observedRows:b.length,distinctObservedPairs:seen.size,
            missingApprovedIndices:missing,unexpectedObservedIndices:unexpected,
            duplicateObservedIndices:duplicates};
}
export function nativeReplay(){
    const db=new DatabaseSync(":memory:");
    try{
        db.exec("CREATE TABLE l(row_id TEXT PRIMARY KEY, code TEXT COLLATE NOCASE);"+
                "CREATE TABLE r(row_id TEXT PRIMARY KEY, code TEXT COLLATE RTRIM);");
        const l=[["l1","A"],["l2","B "],["l3","C"]],r=[["r1","a"],["r2","B"],["r3","C"]];
        for(const row of l)db.prepare("INSERT INTO l VALUES(?,?)").run(...row);
        for(const row of r)db.prepare("INSERT INTO r VALUES(?,?)").run(...row);
        const approved=[["l1","r1"],["l3","r3"]];
        const cases={
            left_equality:"l JOIN r ON l.code=r.code",
            right_equality:"l JOIN r ON r.code=l.code",
            left_using:"l JOIN r USING(code)",
            right_using:"r JOIN l USING(code)",
            explicit_nocase:"r JOIN l ON r.code COLLATE NOCASE=l.code",
            explicit_rtrim:"l JOIN r ON l.code COLLATE RTRIM=r.code",
            explicit_binary:"l JOIN r ON l.code COLLATE BINARY=r.code",
        };
        const outputs={};
        for(const [k,expr] of Object.entries(cases)){
            const rows=db.prepare("SELECT l.row_id AS l_id,r.row_id AS r_id FROM "+expr+" ORDER BY l.row_id,r.row_id").all()
                .map(row=>[row.l_id,row.r_id]);
            outputs[k]={pairs:rows,receipt:comparePairs(approved,rows)};
        }
        return {leftRows:l.length,rightRows:r.length,approved,outputs};
    }finally{db.close();}
}
function load(path){
    const bytes=Buffer.alloc(LIMIT+1);
    if(!lstatSync(path).isFile())throw Error("ordinary local file required");
    const fd=openSync(path,"r");
    try{
        if(!fstatSync(fd).isFile())throw Error("ordinary file required");
        let length=0;
        while(length<bytes.length){
            const n=readSync(fd,bytes,length,bytes.length-length,null);
            if(!n)break;
            length+=n;
        }
        if(length>LIMIT)throw Error("input exceeds budget");
        const raw=bytes.subarray(0,length);
        return {pairs:JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(raw)),
                digest:createHash("sha256").update(raw).digest("hex")};
    }finally{closeSync(fd);}
}
function main(args){
    try{
        if(args.length===1&&args[0]==="--demo"){
            console.log(JSON.stringify(nativeReplay(),null,2));return 0;
        }
        if(![2,4].includes(args.length)||(args.length===4&&
           (args[2]!=="--require-approved-sha256"||!(/^[a-f0-9]{64}$/).test(args[3]))))throw Error("usage");
        const approved=load(args[0]);
        if(args.length===4&&approved.digest!==args[3])throw Error("approval pin mismatch");
        const observed=load(args[1]);
        const result={...comparePairs(approved.pairs,observed.pairs),approvedSha256:approved.digest,observedSha256:observed.digest};
        console.log(JSON.stringify(result,null,2));return result.matches?0:1;
    }catch{
        console.error("Join pair evidence unavailable. Usage: node sqlite-join-pair-receipt.mjs APPROVED.json OBSERVED.json [--require-approved-sha256 HEX]");
        return 2;
    }
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)
    process.exitCode=main(process.argv.slice(2));
