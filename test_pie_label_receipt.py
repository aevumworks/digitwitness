import hashlib,json
from pathlib import Path
import unittest
from pie_label_receipt import expected,review
class PieLabelTests(unittest.TestCase):
    def test_center_translation_preserves_alignment_rotation(self):
        base=expected([1]*4,(0,0),1,1.15,0,True,True)
        moved=expected([1]*4,(3,3),1,1.15,0,True,True)
        for a,b in zip(base,moved):
            self.assertAlmostEqual(b["position"][0]-a["position"][0],3)
            self.assertAlmostEqual(b["position"][1]-a["position"][1],3)
            for k in ("ha","va","rotation"):self.assertEqual(a[k],b[k])
        self.assertEqual([v["ha"] for v in moved],["left","right","right","left"])
        self.assertEqual([v["rotation"] for v in moved],[45,315,45,315])
    def test_position_and_alignment_independent(self):
        a=expected([1,1,1,1],(3,3),1,1,0,True,True)
        b=[dict(v) for v in a]
        b[1]["ha"]="left";b[1]["rotation"]=135
        r=review(a,b)
        self.assertFalse(r["accepted"]);self.assertEqual(r["bad_labels"],[1])
        self.assertEqual(r["field_mismatches"]["position"],0)
        self.assertEqual(r["field_mismatches"]["ha"],1)
        b=[dict(v) for v in a];b[1]["rotation"]-=360
        self.assertTrue(review(a,b)["accepted"])
    def test_invalid_source(self):
        for values in ([],[0,1],[-1,1]):
            with self.assertRaises(ValueError):expected(values,(0,0),1,1,0,True,True)
        with self.assertRaises(ValueError):expected([1,1],(0,0),1,1,0,True,True)
    def test_native_captures(self):
        for tag,version in (("3110","3.11.0"),("3112","3.11.2")):
            raw=(Path(__file__).parent/f"pie-label-{tag}-observed.json").read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),{"3110":"f08b94adc277359b8b6b24a15c8de34ccc9a14100acd810939d416bddad0791d","3112":"191c439917863ba818932b70b9514bd969e2bb2e36c43b6e395ebaa842908578"}[tag])
            d=json.loads(raw)
            self.assertEqual(d["matplotlib"],version)
            a=d["cases"];self.assertEqual(len(a),32)
            self.assertEqual(sum(not x["native"]["accepted"] for x in a),24)
            self.assertEqual(sum(len(x["native"]["bad_labels"]) for x in a),59)
            self.assertEqual({k:sum(x["native"]["field_mismatches"][k] for x in a) for k in ("position","ha","va","rotation")},{"position":0,"ha":46,"va":24,"rotation":23})
            self.assertTrue(all(x["independent_artist_control"]["accepted"] for x in a))
