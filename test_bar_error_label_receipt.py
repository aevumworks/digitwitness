import hashlib,json,random,subprocess,sys,tempfile,unittest
from pathlib import Path
from bar_error_label_receipt import expected_anchors,review
ROOT=Path(__file__).resolve().parent
class AnchorTests(unittest.TestCase):
    def test_native_capture_pins(self):
        for tag,pin in [('3108','e848adc0ab5e17a1c1428b3274191cebd5db1285252a779d07972e15ab48639c'),('3112','3a6f77ada72119d95c894750c27dd02ba0214e56b350e98f2ad7b171237b802f')]:
            data=(ROOT/f'bar-error-label-{tag}-observed.json').read_bytes();self.assertEqual(hashlib.sha256(data).hexdigest(),pin)
            rows=json.loads(data)['rows'];self.assertEqual(len(rows),48)
            self.assertEqual(sum(not r['receipt']['accepted'] for r in rows),36)
            self.assertEqual(sum(len(r['receipt']['different_positions']) for r in rows),148)
            self.assertTrue(all(r['error_segments_match'] and r['corrected'] for r in rows))
    def test_seeded_independent_anchor_coordinates(self):
        rng=random.Random(6810)
        for _ in range(200):
            orientation=rng.choice(['vertical','horizontal']);bars=[];expected=[]
            for i in range(rng.randint(1,12)):
                center=i*5;base=rng.randint(-20,20);value=rng.choice([-1,1])*rng.randint(1,100);error=rng.choice([None,[rng.randint(0,10),rng.randint(0,10)]])
                bars.append(dict(center=center,base=base,value=value,error=error))
                edge=sum([base,value,0 if error is None else error[1] if value>0 else -error[0]])
                expected.append([center,edge] if orientation=='vertical' else [edge,center])
            plan={'orientation':orientation,'bars':bars}
            self.assertEqual(expected_anchors(plan),expected);self.assertTrue(review(plan,expected)['accepted'])
            bad=[a.copy() for a in expected];bad[-1][0]+=1
            self.assertEqual(review(plan,bad)['different_positions'],[len(bad)-1])
            self.assertEqual(review(plan,expected[:-1])['missing'],1)
    def test_literal_file_cli(self):
        plan={'orientation':'vertical','bars':[dict(center=0,base=0,value=10,error=[1,1]),dict(center=1,base=0,value=20,error=None),dict(center=2,base=0,value=30,error=[3,3])]}
        with tempfile.TemporaryDirectory(prefix='label anchors 中文 ') as td:
            p=Path(td);approved=p/'approved.json';actual=p/'actual.json'
            raw=json.dumps(plan).encode();approved.write_bytes(raw);pin=hashlib.sha256(raw).hexdigest()
            cmd=[sys.executable,'-S','-B',str(ROOT/'bar_error_label_receipt.py'),str(approved),str(actual),'--plan-sha256',pin]
            for coords,code in [([[0,11],[1,33],[2,30]],1),([[0,11],[1,20],[2,33]],0)]:
                actual.write_text(json.dumps(coords));before=actual.read_bytes()
                r=subprocess.run(cmd,capture_output=True,timeout=15);self.assertEqual(r.returncode,code)
                if code:self.assertEqual(json.loads(r.stdout)['different_positions'],[1,2])
                self.assertEqual(actual.read_bytes(),before);self.assertEqual(approved.read_bytes(),raw)
            self.assertEqual(subprocess.run(cmd[:-1]+['0'*64],capture_output=True,timeout=15).returncode,2)
if __name__=='__main__':unittest.main()
