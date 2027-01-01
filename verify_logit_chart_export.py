import hashlib
import json
from pathlib import Path
import tempfile
from logit_chart_export import export


def verify():
    n=0
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        cases=[[0,1e-20,.5,1],[1e-100,.1,0,.9,1],[.1,.9],[0,.2,1,.8,0]]
        for i,v in enumerate(cases):
            source=root/f'{i}.json'; raw=json.dumps(v).encode(); source.write_bytes(raw)
            pin=hashlib.sha256(raw).hexdigest(); dst=root/f'{i}.png'
            r=export(source,pin,dst)
            assert r['zeros']==[i for i,p in enumerate(v) if p==0]
            assert r['ones']==[i for i,p in enumerate(v) if p==1]
            assert r['interior']==sum(0<p<1 for p in v)
            assert hashlib.sha256(dst.read_bytes()).hexdigest()==r['png_sha256']
            assert source.read_bytes()==raw
            n+=1
            try: export(source,pin,dst)
            except ValueError: n+=1
            else: raise AssertionError('overwrote output')
            rejected=root/f'{i}-bad.png'
            try: export(source,'0'*64,rejected)
            except ValueError: assert not rejected.exists();n+=1
            else: raise AssertionError('accepted wrong source')
    fixture=Path(__file__).parent/"examples/logit-probability-chart"
    receipt=json.loads((fixture/"normal-cdf-receipt.json").read_text())
    source=(fixture/"normal-cdf.json").read_bytes(); png=(fixture/"normal-cdf.png").read_bytes()
    assert hashlib.sha256(source).hexdigest()==receipt["source_sha256"]
    assert hashlib.sha256(png).hexdigest()==receipt["png_sha256"]
    values=json.loads(source)
    assert receipt["zeros"]==[i for i,p in enumerate(values) if p==0]
    assert receipt["ones"]==[i for i,p in enumerate(values) if p==1]
    from PIL import Image
    import io
    with Image.open(io.BytesIO(png)) as decoded:
        decoded.load(); assert list(decoded.size)==receipt["size"]
    n+=1
    print(f'{n} native file checks passed')

if __name__=='__main__':verify()
