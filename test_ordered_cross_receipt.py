import hashlib,json,random,unittest
from pathlib import Path
from ordered_cross_receipt import expected,review
ROOT=Path(__file__).resolve().parent
class CrossTests(unittest.TestCase):
    def test_captures(self):
        for tag,pin in [('2609','17ece270b264f99f2312b103aef5f10377c6116df7299feb17c4436b9226c400'),('2612','914db12df03353907e39285021a5931391795b3c864248d1d9a9fe4717e3b26e')]:
            raw=(ROOT/f'ordered-cross-{tag}-observed.json').read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),pin)
            rows=json.loads(raw)['rows'];self.assertEqual(len(rows),42);self.assertEqual(sum(not r['receipt']['accepted'] for r in rows),18);self.assertTrue(all(r['corrected'] for r in rows))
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
if __name__=='__main__':unittest.main()
