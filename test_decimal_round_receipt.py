import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from decimal_round_receipt import expected, review

ROOT = Path(__file__).resolve().parent
PINS = {
    "decimal-round-2501-observed.json": "d8a3f3b046b4e9a6978c7cbc4c82b215b49355bbe92e84fab9ece45ad6722358",
    "decimal-round-2700-observed.json": "dcf1965cb75fd9638efea58217720792815545c98640a37fdac0591a29013683",
}


class DecimalRoundTests(unittest.TestCase):
    def plan(self, mode="half_to_even"):
        return dict(precision=7, scale=2, ndigits=1, mode=mode,
                    coefficients=["-135", "-125", "-124", "0", "124", "125", "135", None])

    def test_ties_and_signs(self):
        self.assertEqual(expected(self.plan()), ["-140","-120","-120","0","120","120","140",None])
        self.assertEqual(expected(self.plan("half_towards_infinity")), ["-140","-130","-120","0","120","130","140",None])
        self.assertEqual(expected(self.plan("half_towards_zero")), ["-130","-120","-120","0","120","120","130",None])
        self.assertEqual(expected(self.plan("down")), ["-140","-130","-130","0","120","120","130",None])
        self.assertEqual(expected(self.plan("up")), ["-130","-120","-120","0","130","130","140",None])
        self.assertEqual(expected(self.plan("towards_zero")), ["-130","-120","-120","0","120","120","130",None])
        self.assertEqual(expected(self.plan("towards_infinity")), ["-140","-130","-130","0","130","130","140",None])

    def test_observation_and_roster(self):
        p=self.plan()
        obs=expected(p)
        self.assertTrue(review(p,obs)["matched"])
        obs[1]="-130"
        self.assertEqual(review(p,obs)["changed_indices"],[1])
        self.assertEqual(review(p,obs[:-1])["missing"],1)
        self.assertEqual(review(p,obs+[None])["extra"],1)

    def test_refuses_noncanonical_and_precision_overflow(self):
        for bad in ["-0","01","1.0","1e5",1,True,"١","12345678"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                expected(dict(self.plan(),coefficients=[bad]))
        with self.assertRaises(ValueError):
            expected(dict(precision=2,scale=1,ndigits=0,mode="up",coefficients=["99"]))
        for invalid in [dict(ndigits=-1),dict(scale=8),dict(precision=True),dict(mode="unknown")]:
            with self.assertRaises(ValueError):
                expected(dict(self.plan(),**invalid))

    def test_pinned_native_evidence(self):
        for filename, digest in PINS.items():
            raw=(ROOT/filename).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),digest)
            report=json.loads(raw)
            self.assertEqual(sum(r["calls"] for r in report["counts"].values()),1162)
            self.assertEqual(sum(r["values"] for r in report["counts"].values()),42994)
            self.assertEqual(sum(r["wrong_values"] for r in report["counts"].values()),1526)
            self.assertEqual(sum(r["wrong_calls"] for r in report["counts"].values()),133)
            for e in report["examples"]:
                p={k:e[k] for k in ("precision","scale","ndigits","mode")}
                p["coefficients"]=[e["source"]]
                self.assertEqual(expected(p),[e["expected"]])
                self.assertFalse(review(p,[e["native"]])["matched"])
                self.assertTrue(review(p,[e["expected"]])["matched"])

    def test_cli_unicode_and_pin(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            p=root/"批准的 计划.json"; o=root/"实际 输出.json"
            raw=json.dumps(self.plan()).encode();p.write_bytes(raw)
            sha=hashlib.sha256(raw).hexdigest()
            cmd=[sys.executable,"-S","-B",str(ROOT/"decimal_round_receipt.py"),str(p),str(o),"--plan-sha256",sha]
            o.write_text(json.dumps(expected(self.plan())),encoding="utf8")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            o.write_text("[]",encoding="utf8")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
            p.write_bytes(raw+b" ")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
