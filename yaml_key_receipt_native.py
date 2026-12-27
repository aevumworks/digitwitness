"""Required PyYAML-native checks; independent from dependency-free core suite."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import yaml
from yaml_key_receipt import review

CASES={
 "bool_aliases":"yes: a\non: b\ntrue: c\n1: d\n",
 "numeric_equivalence":"01: a\n1: b\n1.0: c\n",
 "nested_false":"outer:\n  off: a\n  false: b\n  0: c\n",
 "quoted_control":'"on": a\n"true": b\n"1": c\n',
 "exact_duplicate":"k: a\nk: b\n",
 "on_without_collision":"on: [push, pull_request]\n",
 "nested_sequence":"outer: [{on: 1, true: 2}, {k: 3}]",
 "overwritten_mapping":"outer: {a: 1, b: 2}\nouter: {on: 2, true: 3}",
}

def count(value):
    if isinstance(value,dict):
        return len(value)+sum(count(v) for v in value.values())
    if isinstance(value,list):
        return sum(count(v) for v in value)
    return 0

def observations():
    out={}
    for label,source in CASES.items():
        safe=yaml.safe_load(source)
        base=yaml.load(source,Loader=yaml.BaseLoader)
        a=review(source.encode())
        b=review(source.encode(),string_keys=True)
        assert a["reachable_native_entries"]==count(safe)
        assert a["collision_groups"]==b["collision_groups"]
        out[label]={"source_entries":a["source_entries"],"native_reachable_entries":count(safe),
                    "base_loader_reachable_entries":count(base),"native_pair_groups":a["native_entries"],
                    "non_string_keys":a["non_string_keys"],"collision_groups":a["collision_groups"],
                    "ordinary_gate":a["matches"],"string_key_gate":b["matches"]}
    return {"pyyaml":yaml.__version__,"cases":out}

class NativeYamlKeys(unittest.TestCase):
    def test_real_loader_matrix(self):
        measured=observations()
        expected=json.loads(Path(__file__).with_name("observed-yaml-key-receipt.json").read_text(encoding="utf-8"))
        self.assertEqual(measured,expected)
        r=measured["cases"]
        self.assertEqual(r["bool_aliases"]["native_reachable_entries"],1)
        self.assertEqual(r["bool_aliases"]["base_loader_reachable_entries"],4)
        self.assertEqual(r["numeric_equivalence"]["native_reachable_entries"],1)
        self.assertEqual(r["nested_false"]["native_reachable_entries"],2)
        self.assertTrue(r["quoted_control"]["string_key_gate"])
        self.assertTrue(r["on_without_collision"]["ordinary_gate"])
        self.assertFalse(r["on_without_collision"]["string_key_gate"])
        self.assertEqual(r["overwritten_mapping"]["native_pair_groups"],4)
        self.assertEqual(r["overwritten_mapping"]["native_reachable_entries"],2)
        self.assertEqual(r["overwritten_mapping"]["collision_groups"],2)
        self.assertFalse(r["exact_duplicate"]["ordinary_gate"])
    def test_fail_closed_scope(self):
        for text in ("x: &a 1\ny: *a", "x: {<<: {a: 1}}", "---\nx: a\n---\ny: b",
                     "{[a,b]: 1}", "x: !foo bar", ".nan: a", "x: "+"["*33+"0"+"]"*33):
            with self.subTest(text=text), self.assertRaises((ValueError,yaml.YAMLError)):
                review(text.encode())
    def test_cli_scope_and_redaction(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"fixture.yaml"
            p.write_text("yes: confidential-value\ntrue: secret-value\n",encoding="utf-8")
            result=subprocess.run([sys.executable,"-B",str(Path(__file__).with_name("yaml_key_receipt.py")),str(p)],
                                  capture_output=True,text=True,check=False)
            self.assertEqual(result.returncode,1)
            self.assertNotIn("confidential-value",result.stdout)
            self.assertNotIn("secret-value",result.stdout)
            self.assertEqual(json.loads(result.stdout)["collision_groups"],1)
            p.write_text("private-key: hidden1\nprivate-key: hidden2\n",encoding="utf-8")
            redacted=subprocess.run([sys.executable,"-B",str(Path(__file__).with_name("yaml_key_receipt.py")),str(p)],capture_output=True,text=True)
            self.assertEqual(redacted.returncode,1)
            self.assertNotIn("private-key",redacted.stdout)
            p.write_text("on: [push]",encoding="utf-8")
            result=subprocess.run([sys.executable,"-B",str(Path(__file__).with_name("yaml_key_receipt.py")),str(p),"--string-keys"],
                                  capture_output=True,text=True)
            self.assertEqual(result.returncode,1)

if __name__=="__main__":
    print(json.dumps(observations(),indent=2))
    unittest.main()
