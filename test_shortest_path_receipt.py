import hashlib,json,itertools,subprocess,sys,tempfile,unittest
from pathlib import Path
from shortest_path_receipt import distances,review
from shortest_path_replay import graphs

ROOT=Path(__file__).resolve().parent

def bellman(graph):
    n=len(graph);rows=[]
    for start in range(n):
        current=[None]*n;current[start]=0
        for _ in range(n-1):
            nxt=current[:]
            for i,row in enumerate(graph):
                if current[i] is None:continue
                for j,w in enumerate(row):
                    if w and (nxt[j] is None or current[i]+w<nxt[j]):nxt[j]=current[i]+w
            current=nxt
        rows.append(current)
    return rows

class ShortestPathTest(unittest.TestCase):
    def test_exhaustive_three_vertex_graphs(self):
        for edges in itertools.product(range(3),repeat=6):
            it=iter(edges);g=[[0 if i==j else next(it) for j in range(3)] for i in range(3)]
            self.assertEqual(distances(g),bellman(g))

    def test_native_captured_layouts(self):
        observed=json.loads((ROOT/"shortest-path-observed.json").read_text())
        self.assertEqual(observed["graphs"],list(graphs()))
        seen=set();wrong=[]
        for row in observed["cases"]:
            key=(row["graph_id"],row["layout"],row["method"]);self.assertNotIn(key,seen);seen.add(key)
            g=observed["graphs"][key[0]]
            self.assertEqual(distances(g),bellman(g))
            report=review(g,row["output"])
            self.assertEqual(report["different_count"],row["different_count"])
            if not report["match"]:wrong.append(key)
        self.assertEqual(seen,set(itertools.product(range(12),("C","F","stride","F-to-C"),("auto","FW","D"))))
        self.assertEqual(set(wrong),set(itertools.product(range(12),("F",),("auto","FW"))))

    def test_cli_approval_and_disconnected(self):
        g=[[0,2,0],[0,0,0],[0,0,0]]
        want=[[0,2,None],[None,0,None],[None,None,0]]
        self.assertEqual(distances(g),want)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"plan.json";q=Path(td)/"output.json"
            p.write_text(json.dumps(g),encoding="utf8");pin=hashlib.sha256(p.read_bytes()).hexdigest()
            for target,code in [(want,0),([[0,2,0],[0,0,0],[0,0,0]],1),([[0]],2)]:
                q.write_text(json.dumps(target),encoding="utf8");before=q.read_bytes()
                for approval,expected in ((pin,code),("0"*64,2)):
                    r=subprocess.run([sys.executable,"-S","-B",str(ROOT/"shortest_path_receipt.py"),str(p),str(q),"--require-graph-sha256",approval],capture_output=True,timeout=6)
                    self.assertEqual(r.returncode,expected,r.stderr)
                    self.assertEqual(q.read_bytes(),before)
