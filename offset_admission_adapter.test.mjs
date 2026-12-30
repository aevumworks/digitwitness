import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {admit} from './offset_admission_adapter.mjs';

test("retains source, offset, and microsecond UTC value",()=>{
  const s="2026-01-01T00:00:00.123456+05:30";
  assert.deepEqual(admit(s),{source_sha256:createHash("sha256").update(s).digest("hex"),
    offset_minutes:330,utc:"2025-12-31T18:30:00.123456+00:00"});
  assert.equal(admit("0099-12-31T23:59:59.000001-00:01").utc,"0100-01-01T00:00:59.000001+00:00");
  assert.equal(admit("2000-02-29T12:30:00.000000Z").utc,"2000-02-29T12:30:00+00:00");
});
test("refuses malformed or out-of-profile dates and offsets",()=>{
  for(const s of ["2025-02-29T00:00:00Z","1900-02-29T00:00:00Z","2026-01-01T00:00:00+05:75",
    "2026-01-01T00:00:00-00:00","2026-01-01T00:00:00.1234567Z","2026-01-01T00:00:00Z\n",
    "0001-01-01T00:00:00+00:01","9999-12-31T23:59:59-00:01","2026-01-01T00:00:60Z","0"])
    assert.throws(()=>admit(s));
});
test("CLI returns only receipt or controlled rejection",()=>{
  const s="2026-01-01T00:00:00.000001Z";
  for(const [raw,code] of [[s,0],["2025-02-30T00:00:00Z",2]]) {
    const p=spawnSync(process.execPath,["offset_admission_adapter.mjs",raw],{encoding:"utf8"});
    assert.equal(p.status,code,p.stderr);
    if(code===0)assert.deepEqual(JSON.parse(p.stdout),admit(raw));else assert.equal(p.stdout,"");
  }
});
