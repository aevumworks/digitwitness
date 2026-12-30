"""Compare ordered category roster and decoded rows independently."""
import argparse,hashlib,json,re
from pathlib import Path

def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate field")
        d[k]=v
    return d

def decode(raw):
    if not raw or len(raw)>2*1024*1024:raise ValueError("capture byte budget")
    d=json.loads(raw,object_pairs_hook=unique)
    if not isinstance(d,dict) or set(d)!={"domain","ordered","values"}:
        raise ValueError("capture schema")
    domain,ordered,values=d["domain"],d["ordered"],d["values"]
    def text(v):return isinstance(v,str) and len(v)<=256
    if not isinstance(values,list) or len(values)>100000 or any(v is not None and not text(v) for v in values):
        raise ValueError("row capture")
    if domain is None:
        if ordered is not None:raise ValueError("plain values must not claim category order")
    elif (not isinstance(domain,list) or len(domain)>1000 or any(not text(v) for v in domain)
          or len(set(domain))!=len(domain) or type(ordered) is not bool or
          not {v for v in values if v is not None}<=set(domain)):
        raise ValueError("category declaration")
    return d

def review(approved,received,pin):
    if not isinstance(pin,str) or not re.fullmatch(r"[0-9a-f]{64}",pin) or hashlib.sha256(approved).hexdigest()!=pin:
        raise ValueError("approved receipt hash mismatch")
    a,b=decode(approved),decode(received)
    if a["domain"] is None:raise ValueError("approved category roster required")
    values_equal=a["values"]==b["values"]
    domain_equal=a["domain"]==b["domain"]
    order_equal=a["ordered"] is b["ordered"]
    return {"matched":values_equal and domain_equal and order_equal,
            "decoded_rows_match":values_equal,"domain_matches":domain_equal,"ordered_flag_matches":order_equal,
            "approved_rows":len(a["values"]),"observed_rows":len(b["values"]),
            "approved_categories":len(a["domain"]),"observed_categories":None if b["domain"] is None else len(b["domain"]),
            "approved_sha256":pin,"observed_sha256":hashlib.sha256(received).hexdigest()}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("approved",type=Path);p.add_argument("observed",type=Path);p.add_argument("--require-approved-sha256",required=True);a=p.parse_args()
    def read(path):
        with path.open("rb") as f:return f.read(2*1024*1024+1)
    try:r=review(read(a.approved),read(a.observed),a.require_approved_sha256)
    except (OSError,ValueError,TypeError,RecursionError):p.exit(2,"category evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
