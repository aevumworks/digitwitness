"""Review exact integer words, sign declaration and decoded non-missing values."""
import argparse,json
from pathlib import Path

def review(dtype,raw,marker,observed):
    if dtype not in ("int8","uint8","int16","uint16","int32","uint32"):
        raise ValueError("supported integer storage: signed/unsigned 8,16,32")
    if marker not in (None,"true","false"):
        raise ValueError("invalid sign marker")
    if not isinstance(raw,list) or not 1<=len(raw)<=100000:
        raise ValueError("expected bounded nonmissing ordered raw words")
    if not isinstance(observed,dict):
        raise ValueError("observed object required")
    bits=int(dtype.removeprefix("uint") if dtype.startswith("u") else dtype.removeprefix("int"))
    mod=1<<bits; signed=not dtype.startswith("u")
    low=-(mod//2) if signed else 0
    high=mod//2-1 if signed else mod-1
    if any(type(v) is not int or not low<=v<=high for v in raw):
        raise ValueError("raw values outside declared storage")
    decode_signed=(marker=="false" or (marker is None and signed))
    want=[((v%mod)-mod if decode_signed and v%mod>=mod//2 else v%mod) for v in raw]
    got=observed.get("decoded")
    stored=observed.get("raw")
    if not isinstance(got,list) or not isinstance(stored,list) or any(type(v) is not int for v in got+stored):
        raise ValueError("observed raw and decoded integer rosters required")
    issues=[]
    if observed.get("dtype")!=dtype: issues.append("storage_dtype")
    if observed.get("marker")!=marker: issues.append("sign_declaration")
    if stored!=raw:issues.append("raw_values")
    if got!=want:issues.append("decoded_values")
    return {"matches":not issues,"issues":issues,"expected_decoded":want}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("input",type=Path);a=p.parse_args()
    try:
        d=json.loads(a.input.read_text(encoding="utf8"))
        if not isinstance(d,dict):raise ValueError("object required")
        r=review(**d);print(json.dumps(r,indent=2));return int(not r["matches"])
    except (ValueError,TypeError,KeyError,OSError) as e:
        print(json.dumps({"error":str(e)}));return 2
if __name__=="__main__":raise SystemExit(main())
