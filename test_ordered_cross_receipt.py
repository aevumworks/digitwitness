import hashlib,json,random,subprocess,sys,unittest
from pathlib import Path
from ordered_cross_receipt import expected,review
ROOT=Path(__file__).resolve().parent
class CrossTests(unittest.TestCase):
    def test_captures(self):
        for tag,pin in [('2609','1fc55a6cc44813efa4bf93a446f24e2c13ce69a13f32dfd66637a28f9581d85e'),('2612','0e7c77af5beb1c4537006c0028514a59cf3a5433ef30ae3e52a26c75c1466ce5')]:
            raw=(ROOT/f'ordered-cross-{tag}-observed.json').read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),pin)
            capture=json.loads(raw);self.assertEqual((capture['pandas'],capture['numpy']),('3.1.2','2.3.5'));rows=capture['rows'];self.assertEqual(len(rows),42);self.assertEqual(sum(not r['receipt']['accepted'] for r in rows),18);self.assertTrue(all(r['corrected'] for r in rows))
    def test_orientation_and_zero_fill(self):
        plan={'basis':['lon','lat','z'],'left':{'lon':1,'lat':2},'right':{'lon':4,'lat':5,'z':6},'missing':'zero'}
        self.assertEqual(expected(plan),{'lon':12,'lat':-6,'z':-3})
        self.assertFalse(review(plan,{'lon':-12,'lat':6,'z':3})['accepted'])
        self.assertTrue(review(plan,{'z':-3,'lat':-6,'lon':12})['accepted'])
        rng=random.Random(2197)
        for _ in range(300):
            a=[rng.randint(-10000,10000) for _ in range(3)];b=[rng.randint(-10000,10000) for _ in range(3)]
            p={'basis':['x','y','z'],'left':dict(zip('xyz',a)),'right':dict(zip('xyz',b)),'missing':'zero'}
            out=expected(p);self.assertEqual(sum(x*out[k] for k,x in zip('xyz',a)),0);self.assertEqual(sum(x*out[k] for k,x in zip('xyz',b)),0)
            q={**p,'basis':['y','x','z']};self.assertEqual(expected(q),{k:-v for k,v in out.items()})
    def test_actual_native_file_cli(self):
        root=ROOT/'examples/ordered-cross-demo';plan=root/'plan.json';raw=plan.read_bytes()
        pin='29fc44ae22e8827365e9285659ac9812cbbc66935eee088608284c1f6312149c'
        self.assertEqual(hashlib.sha256(raw).hexdigest(),pin)
        for name,code,digest in [('native',1,'122a5710e2b13478969f4bbd439edbabcc420992dd9947d3713dfa606209303e'),('verified',0,'e8375b4343bd559ad832d2794266f8999f36e0083c76ac61d5345caf0faae402')]:
            path=root/(name+'.json');before=path.read_bytes();self.assertEqual(hashlib.sha256(before).hexdigest(),digest)
            cmd=[sys.executable,'-S','-B',str(ROOT/'ordered_cross_receipt.py'),str(plan),str(path),'--plan-sha256',pin]
            r=subprocess.run(cmd,capture_output=True,timeout=15);self.assertEqual(r.returncode,code)
            self.assertEqual(json.loads(r.stdout)['different_components'],['lon','lat','z'] if code else [])
            self.assertEqual((plan.read_bytes(),path.read_bytes()),(raw,before))
        self.assertEqual(subprocess.run(cmd[:-1]+['0'*64],capture_output=True,timeout=15).returncode,2)
if __name__=='__main__':unittest.main()
