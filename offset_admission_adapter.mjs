/** Reproduce the bounded known-offset Python receipt without fractional Date coercion. */
import { createHash } from 'node:crypto';
import {pathToFileURL} from 'node:url';
const PAT=/^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,6}))?(Z|([+-])(\d{2}):?(\d{2}))$/;
export function admit(raw) {
  if (typeof raw!=="string" || raw.length>40) throw new TypeError("literal bounded timestamp required");
  const a=PAT.exec(raw);
  if (!a || a[0]!==raw) throw new RangeError("explicit known offset with seconds required");
  const [y,mo,d,h,m,s]=a.slice(1,7).map(Number);
  const fraction=(a[7]??"").padEnd(6,"0");
  let offset=0;
  if (a[8]!=="Z") {
    const hh=Number(a[10]),mm=Number(a[11]);
    if(hh>23 || mm>59 || (a[9]==="-" && hh===0 && mm===0)) throw new RangeError("offset component or unknown offset");
    offset=(60*hh+mm)*(a[9]==="-"?-1:1);
  }
  if(y<1||y>9999||mo<1||mo>12||d<1||d>31||h>23||m>59||s>59)throw new RangeError("calendar component");
  const local=new Date(0);
  // setUTCFullYear does not apply the Date.UTC year-0..99 compatibility offset.
  local.setUTCFullYear(y,mo-1,d);local.setUTCHours(h,m,s,0);
  if(local.getUTCFullYear()!==y||local.getUTCMonth()!==mo-1||local.getUTCDate()!==d||
     local.getUTCHours()!==h||local.getUTCMinutes()!==m||local.getUTCSeconds()!==s)throw new RangeError("invalid calendar date");
  const utc=new Date(local.getTime()-offset*60000);
  if(utc.getUTCFullYear()<1||utc.getUTCFullYear()>9999)throw new RangeError("UTC outside profile");
  // Integer seconds are exact throughout 0001–9999. Fraction remains lexical.
  const base=utc.toISOString().slice(0,19);
  return {source_sha256:createHash("sha256").update(raw,"utf8").digest("hex"),
          offset_minutes:offset,utc:base+(fraction==="000000"?"":"."+fraction)+"+00:00"};
}


if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) {
  try {
    if(process.argv.length!==3)throw new Error("one literal timestamp required");
    console.log(JSON.stringify(admit(process.argv[2])));
  } catch {
    console.error("timestamp evidence unavailable");process.exitCode=2;
  }
}
