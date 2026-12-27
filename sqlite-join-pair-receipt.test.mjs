import {test} from "node:test";
import assert from "node:assert/strict";
import {comparePairs,nativeReplay} from "./sqlite-join-pair-receipt.mjs";
import {readFileSync,mkdtempSync,writeFileSync,rmSync} from "node:fs";
import {join} from "node:path";
import {tmpdir} from "node:os";
import {spawnSync} from "node:child_process";
import {fileURLToPath} from "node:url";
import {createHash} from "node:crypto";

test("actual native joins preserve equal counts while changing pair identities",()=>{
    const actual=nativeReplay();
    assert.deepEqual(actual,JSON.parse(readFileSync(new URL("observed-sqlite-join-pairs.json",import.meta.url),"utf8")));
    assert.equal(actual.outputs.left_equality.receipt.observedRows,2);
    assert.equal(actual.outputs.right_equality.receipt.observedRows,2);
    assert.equal(actual.outputs.left_equality.receipt.matches,true);
    assert.equal(actual.outputs.right_equality.receipt.matches,false);
});
test("pair inventory CLI refuses missing, unexpected, duplicate and malformed evidence",()=>{
    const d=mkdtempSync(join(tmpdir(),"join-pair-"));
    try{
        const a=join(d,"approved.json"),b=join(d,"received.json");
        const approved=[["left-1","right-1"],["left-2","right-2"]];
        writeFileSync(a,JSON.stringify(approved));
        const pin=createHash("sha256").update(readFileSync(a)).digest("hex");
        const script=fileURLToPath(new URL("sqlite-join-pair-receipt.mjs",import.meta.url));
        const call=(observed,p=pin)=>{
            writeFileSync(b,JSON.stringify(observed));
            return spawnSync(process.execPath,[script,a,b,"--require-approved-sha256",p],{encoding:"utf8",timeout:5000});
        };
        for(const [rows,code,missing,unexpected,dup] of [
            [[...approved].reverse(),0,[],[],[]],
            [[approved[0],approved[0]],1,[1],[],[1]],
            [[approved[0],["left-2","right-1"]],1,[1],[1],[]],
            [[],1,[0,1],[],[]],
            [[...approved,["stranger","wrong"]],1,[],[2],[]],
            [[["left-1",1]],2],[[["left-1"]],2]]){
            const r=call(rows);assert.equal(r.status,code,r.stderr);
            if(code===2){assert.equal(r.stdout,"");continue;}
            const result=JSON.parse(r.stdout);
            assert.deepEqual([result.missingApprovedIndices,result.unexpectedObservedIndices,result.duplicateObservedIndices],
                             [missing,unexpected,dup]);
            assert.ok(!r.stdout.includes("left-1"));
        }
        assert.equal(call(approved,"0".repeat(64)).status,2);
        assert.throws(()=>comparePairs([approved[0],approved[0]],approved));
        assert.throws(()=>comparePairs([Array(2)],approved));
        assert.throws(()=>comparePairs(approved,Array(1)));
    }finally{rmSync(d,{recursive:true,force:true});}
});
