import unittest
from shortest_path_receipt import distances
from predecessor_witness import review
class PredecessorTests(unittest.TestCase):
    def test_any_tie_and_wrong_witness_even_if_distances_exact(self):
        g=[[0,1,1,0],[0,0,0,1],[0,0,0,1],[0,0,0,0]]
        d=distances(g)
        p=[[None,0,0,1],[None,None,None,1],[None,None,None,2],[None,None,None,None]]
        self.assertTrue(review(g,dict(distances=d,predecessors=p))["match"])
        p[0][3]=2
        self.assertTrue(review(g,dict(distances=d,predecessors=p))["match"])
        for bad in (0,3,-1,99,None):
            p[0][3]=bad;r=review(g,dict(distances=d,predecessors=p))
            self.assertTrue(r["distance_match"]);self.assertEqual(r["wrong_predecessor_positions"],[[0,3]])
        p[0][3]=1;p[3][0]=0
        self.assertEqual(review(g,dict(distances=d,predecessors=p))["wrong_predecessor_positions"],[[3,0]])
    def test_cli_exact_wrong_and_bad_pin(self):
        import hashlib,json,subprocess,sys
        from pathlib import Path
        from tempfile import TemporaryDirectory
        g=[[0,2,0],[0,0,1],[0,0,0]]
        d=distances(g);p=[[None,0,1],[None,None,1],[None,None,None]]
        with TemporaryDirectory() as tmp:
            src=Path(tmp)/"graph.json";dest=Path(tmp)/"result.json"
            raw=json.dumps(g).encode();src.write_bytes(raw);pin=hashlib.sha256(raw).hexdigest()
            for prev,code in ((1,0),(0,1)):
                p[0][2]=prev;out=json.dumps(dict(distances=d,predecessors=p)).encode();dest.write_bytes(out)
                cmd=[sys.executable,"-S","-B","predecessor_witness.py",str(src),str(dest),"--graph-sha256"]
                self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,code)
                self.assertEqual(subprocess.run(cmd+["0"*64],capture_output=True).returncode,2)
                self.assertEqual(src.read_bytes(),raw);self.assertEqual(dest.read_bytes(),out)
