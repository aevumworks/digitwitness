"""Review pinned FFT shape and observed destination facts without NumPy."""
import argparse,json,re
from sparse_slice_review import read,sha,decode,fields,roster
from fft_shape_receipt import expected_shape

def review(plan_raw,pin,capture_raw):
    if not re.fullmatch(r"[0-9a-f]{64}",pin) or sha(plan_raw)!=pin:raise ValueError("unapproved plan")
    p,c=decode(plan_raw),decode(capture_raw);fields(p,("schema","cases"));fields(c,("schema","plan_sha256","cases"))
    if p["schema"]!="fft-destination-plan-v1" or c["schema"]!="fft-destination-capture-v1" or c["plan_sha256"]!=pin:raise ValueError("invalid/stale capture")
    a,b=roster(p["cases"]),roster(c["cases"])
    if set(a)!=set(b):raise ValueError("case roster mismatch")
    rows=[]
    for k,r in sorted(a.items()):
        fields(r,("id","input_shape","transform","axes","lengths","dtype"))
        want=expected_shape(r["input_shape"],r["transform"],r["axes"],r["lengths"])
        if r["dtype"] not in ("complex128","float64"):raise ValueError("unsupported dtype")
        obs=b[k];fields(obs,("id","returned_shape","buffer_shape","dtype","same_buffer","return_equal_reference","buffer_equal_reference"))
        for field in ("returned_shape","buffer_shape"):
            if type(obs[field]) is not list or not 1<=len(obs[field])<=16 or any(type(x) is not int or x<1 for x in obs[field]):raise ValueError("invalid shape")
        for field in ("same_buffer","return_equal_reference","buffer_equal_reference"):
            if type(obs[field]) is not bool:raise ValueError("invalid observation flag")
        if type(obs["dtype"]) is not str:raise ValueError("invalid dtype")
        checks={"returned_shape":tuple(obs["returned_shape"])==want,
                "buffer_shape":tuple(obs["buffer_shape"])==want,"dtype":obs["dtype"]==r["dtype"],
                "same_buffer":obs["same_buffer"],"returned_reference_match":obs["return_equal_reference"],"buffer_reference_match":obs["buffer_equal_reference"]}
        rows.append({"id":k,"checks":checks,"matches":all(checks.values())})
    return {"cases":len(rows),"matches":sum(r["matches"] for r in rows),"rows":rows,"plan_sha256":pin,"capture_sha256":sha(capture_raw)}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan");p.add_argument("capture");p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:r=review(read(a.plan),a.require_plan_sha256,read(a.capture))
    except (ValueError,OSError,TypeError,UnicodeError,RecursionError):
        print(json.dumps({"status":"unavailable"}));return 2
    print(json.dumps(r,sort_keys=True));return int(r["matches"]!=r["cases"])
if __name__=="__main__":raise SystemExit(main())
