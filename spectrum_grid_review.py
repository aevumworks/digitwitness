"""Verify an approved 1-D real-spectrum delivery grid, not transform accuracy."""
import argparse,json,struct,math
from fractions import Fraction
from sparse_slice_review import read,sha,decode,fields

LIMIT_N=1_000_000
META=("input_length","transform_length","axis","normalization","sample_rate_hz","encoding","payload_sha256")

def metadata(obj):
    fields(obj,META)
    for k in ("input_length","transform_length"):
        if type(obj[k]) is not int or not 2<=obj[k]<=LIMIT_N:raise ValueError("length")
    if type(obj["axis"]) is not int or obj["axis"]!=0:raise ValueError("only one real axis 0")
    if obj["normalization"] not in ("backward","forward","ortho"):raise ValueError("normalization")
    if type(obj["sample_rate_hz"]) is not int or not 1<=obj["sample_rate_hz"]<=1_000_000_000:raise ValueError("integer sample rate")
    if obj["encoding"]!="complex128-le":raise ValueError("encoding")
    p=obj["payload_sha256"]
    if type(p) is not str or len(p)!=64 or any(c not in "0123456789abcdef" for c in p):raise ValueError("payload hash")
    return obj

def review(plan_raw,pin,capture_raw,payload):
    if type(payload) is not bytes or len(payload)>16*(LIMIT_N//2+1):raise ValueError("payload budget")
    if sha(plan_raw)!=pin:raise ValueError("unapproved plan")
    plan,capture=decode(plan_raw),decode(capture_raw)
    fields(plan,("schema","metadata"));fields(capture,("schema","plan_sha256","metadata","inverse_length"))
    if plan["schema"]!="spectrum-grid-plan-v1" or capture["schema"]!="spectrum-grid-capture-v1" or capture["plan_sha256"]!=pin:raise ValueError("invalid/stale capture")
    p,o=metadata(plan["metadata"]),metadata(capture["metadata"])
    inverse=capture["inverse_length"]
    if inverse is not None and (type(inverse) is not int or not 1<=inverse<=LIMIT_N):raise ValueError("inverse length")
    n=p["transform_length"];bins=n//2+1
    valid_size=len(payload)==16*bins
    valid_finite=valid_size and all(math.isfinite(x) for pair in struct.iter_unpack("<dd",payload) for x in pair)
    actual_hash=sha(payload)
    checks={k:p[k]==o[k] for k in META}
    checks.update(payload_size=valid_size,finite_bins=valid_finite,actual_payload_hash=actual_hash==p["payload_sha256"]==o["payload_sha256"],inverse_length=inverse==n)
    step=Fraction(p["sample_rate_hz"],n)
    end=step*(bins-1)
    return {"scope":"approved_1d_real_spectrum_metadata_payload_and_observed_inverse_length","matched":all(checks.values()),"checks":checks,"plan_sha256":pin,"capture_sha256":sha(capture_raw),"bin_count":bins,"bin_step_hz":str(step),"last_bin_hz":str(end),"nyquist_bin_present":n%2==0,"numerical_accuracy_verified":False}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan");p.add_argument("capture");p.add_argument("payload");p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:
        with open(a.payload,"rb") as f:
            payload=f.read(16*(LIMIT_N//2+1)+1)
        if len(payload)>16*(LIMIT_N//2+1):raise ValueError("payload budget")
        r=review(read(a.plan),a.require_plan_sha256,read(a.capture),payload)
    except (ValueError,OSError,TypeError,UnicodeError,RecursionError):
        print(json.dumps({"status":"unavailable"}));return 2
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
