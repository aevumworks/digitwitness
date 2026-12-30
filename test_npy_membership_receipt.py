import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

from npy_membership_receipt import array,review,MAGIC
from mixed_membership_receipt import sha


def npy_header(header,payload,version):
    raw=header.encode("ascii")
    fmt="<H" if version==1 else "<I"
    offset=8+struct.calcsize(fmt)
    padded=raw+b" "*((-(offset+len(raw)+1))%64)+b"\n"
    return MAGIC+bytes((version,0))+struct.pack(fmt,len(padded))+padded+payload


def npy(descr,values,version=1):
    code={"<i8":"<q",">i8":">q","<f8":"<d",">f8":">d","|b1":"B"}[descr]
    header=repr({"descr":descr,"fortran_order":False,"shape":(len(values),)})
    return npy_header(header,b"".join(struct.pack(code,v) for v in values),version)


class NPYTests(unittest.TestCase):
    def test_cross_endian_and_cli_controls(self):
        for end_a in "<>":
            for end_b in "<>":
                for version in (1,2):
                    a=npy(end_a+"i8",[2**53,2**53+1,-1,0],version)
                    b=npy(end_b+"f8",[float(2**53),-0.,0.5,float("nan"),float("inf")],version)
                    good=npy("|b1",[1,0,0,1],version)
                    wrong=npy("|b1",[0,1,0,1],version)
                    self.assertTrue(review(a,b,good,sha(a),sha(b))["matched"])
                    r=review(a,b,wrong,sha(a),sha(b))
                    self.assertEqual(r["false_positive_ordinals"],[1])
                    self.assertEqual(r["false_negative_ordinals"],[0])
        with tempfile.TemporaryDirectory() as d:
            p,q,m=[Path(d)/s for s in ("a.npy","b.npy","m.npy")]
            p.write_bytes(a);q.write_bytes(b)
            for data,pin,code in ((good,sha(a),0),(wrong,sha(a),1),(good,"0"*64,2),(npy("|b1",[1]),sha(a),2)):
                m.write_bytes(data)
                run=subprocess.run([sys.executable,"-S","-B","-m","npy_membership_receipt",str(p),str(q),str(m),
                    "--require-integers-sha256",pin,"--require-floats-sha256",sha(b)],capture_output=True)
                self.assertEqual(run.returncode,code,run.stderr)
                if code<2:self.assertEqual(json.loads(run.stdout)["matched"],code==0)

    def test_full_row_budget_stream_preserves_exact_ordinals(self):
        n=200000
        base=2**53
        keys=[float(base+i*10000) for i in range(20)]
        a=npy(">i8",range(base,base+n),2)
        b=npy("<f8",keys,1)
        expected=[i%10000==0 for i in range(n)]
        good=npy("|b1",expected,2)
        self.assertEqual(review(a,b,good,sha(a),sha(b))["expected_matches"],20)
        changed=expected[:]
        changed[0],changed[1]=False,True
        changed[-1]=True
        wrong=review(a,b,npy("|b1",changed),sha(a),sha(b))
        self.assertEqual(wrong["false_positive_ordinals"],[1,n-1])
        self.assertEqual(wrong["false_negative_ordinals"],[0])
        self.assertEqual(wrong["observed_matches"],21)
        empty=npy("<i8",[])
        zero=review(empty,b,npy("|b1",[]),sha(empty),sha(b))
        self.assertTrue(zero["matched"])
        self.assertEqual(zero["rows"],0)

    def test_reject_pickle_shapes_and_noncanonical_bytes(self):
        valid=npy("<i8",[1])
        for data in (valid[:-1],valid+b"x",valid.replace(b"'<i8'",b"'|O8'"),
            npy_header("{'descr':'<i8','fortran_order':False,'shape':(1,1)}",b"\0"*8,1),
            npy_header("{'descr':'<i8','descr':'<i8','shape':(1,)}",b"\0"*8,1),
            npy_header("{'descr':'<i8','fortran_order':False,'shape':(200001,)}",b"",1)):
            with self.assertRaises((ValueError,SyntaxError)):array(data,"integer")
        with self.assertRaises(ValueError):array(npy("|b1",[2]),"mask")
        self.assertEqual(array(npy("<i8",[]),"integer"),[])
