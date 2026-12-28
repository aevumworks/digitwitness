"""Install-free trial of the actual NPY verification command on synthetic arrays."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory


def sha(b):
    return hashlib.sha256(b).hexdigest()


def fixture(descr,values,version=1):
    # Independent writer for a narrow, ordinary synthetic NPY test fixture.
    code={"<i8":"<q",">f8":">d","|b1":"B"}[descr]
    header=("{'descr': %r, 'fortran_order': False, 'shape': (%d,), }"%(descr,len(values))).encode()
    fmt="<H" if version==1 else "<I"
    padding=(-(8+struct.calcsize(fmt)+len(header)+1))%64
    header+=b" "*padding+b"\n"
    return b"\x93NUMPY"+bytes((version,0))+struct.pack(fmt,len(header))+header+b"".join(struct.pack(code,v) for v in values)


def trial():
    n=10000
    base=1_700_000_000_000_000_000
    integers=list(range(base,base+n))
    floats=[float(i) for i in range(base,base+n,512)]
    # Independent numeric equality reference; deliberately rounded candidate.
    exact=[any(i==f for f in floats) for i in integers]
    rounded=[float(i) in floats for i in integers]
    positives=[i for i,(x,y) in enumerate(zip(exact,rounded)) if not x and y]
    assert positives and sum(exact)==20
    swapped=exact.copy();swapped[0],swapped[1]=False,True
    assert sum(swapped)==sum(exact)
    records=[]
    with TemporaryDirectory(prefix="digitwitness-npy-") as temp:
        root=Path(temp)/"输入 arrays";root.mkdir()
        a=root/"approved 整数.npy";b=root/"approved 浮点.npy";m=root/"observed mask.npy"
        a_bytes=fixture("<i8",integers);b_bytes=fixture(">f8",floats,2)
        a.write_bytes(a_bytes);b.write_bytes(b_bytes);pa,pb=sha(a_bytes),sha(b_bytes)
        cases=[
            ("exact",fixture("|b1",exact),pa,pb,0,0,0),
            ("rounded",fixture("|b1",rounded),pa,pb,1,len(positives),0),
            ("equal_count_wrong_rows",fixture("|b1",swapped),pa,pb,1,1,1),
            ("short_mask",fixture("|b1",exact[:-1]),pa,pb,2,None,None),
            ("noncanonical_boolean",fixture("|b1",[2]+exact[1:]),pa,pb,2,None,None),
            ("wrong_source_pin",fixture("|b1",exact),"0"*64,pb,2,None,None),
        ]
        for name,blob,pin_a,pin_b,code,fp,fn in cases:
            m.write_bytes(blob)
            r=subprocess.run([sys.executable,"-S","-B","-m","npy_membership_receipt",str(a),str(b),str(m),
                       "--require-integers-sha256",pin_a,"--require-floats-sha256",pin_b],
                       cwd=Path(__file__).resolve().parent,capture_output=True,timeout=30)
            assert r.returncode==code,(name,r.stderr)
            if code<2:
                receipt=json.loads(r.stdout)
                assert receipt["matched"]==(code==0)
                assert len(receipt["false_positive_ordinals"])==fp and len(receipt["false_negative_ordinals"])==fn
                if name=="rounded":assert receipt["false_positive_ordinals"]==positives
                if name=="equal_count_wrong_rows":assert receipt["false_positive_ordinals"]==[1] and receipt["false_negative_ordinals"]==[0]
                assert receipt["expected_matches"]==sum(exact)
            else:
                assert not r.stdout
            assert a.read_bytes()==a_bytes and b.read_bytes()==b_bytes and m.read_bytes()==blob
            records.append({"case":name,"exit":code,"false_positives":fp,"false_negatives":fn})
    return {"rows":n,"lookup_rows":len(floats),"exact_matches":sum(exact),"rounded_matches":sum(rounded),
            "source_arrays_unchanged":True,"cases":records}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--json",action="store_true");args=p.parse_args()
    result=trial()
    if args.json:print(json.dumps(result,sort_keys=True,indent=2))
    else:
        print(f"{result['rows']:,} rows; exact {result['exact_matches']} vs rounded {result['rounded_matches']}")
        for c in result["cases"]:print(f"{c['case']:<25s} exit={c['exit']} false positives={c['false_positives']} false negatives={c['false_negatives']}")
        print("Independent original arrays remained unchanged; temporary fixtures removed.")
