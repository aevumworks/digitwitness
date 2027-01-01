"""Native NumPy selection outputs, verified as actual ordinary raw files."""
import hashlib,json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent/"studies"/"mask-selection"))
from bounded_mask_take import select
from raw_mask_delivery_receipt import review
sha=lambda b:hashlib.sha256(b).hexdigest()
def run():
    rng=np.random.default_rng(1546)
    n=1_000_000
    mask=rng.random(n)<.5
    x=[np.arange(n,dtype=np.int64),rng.normal(size=n),rng.integers(-1000,1000,n,dtype=np.int32)]
    with TemporaryDirectory() as d:
        root=Path(d);src=root/"source";out=root/"out";src.mkdir();out.mkdir()
        mb=mask.astype(np.uint8).tobytes();(src/"mask").write_bytes(mb)
        cols=[]
        for i,arr in enumerate(x):
            raw=arr.tobytes();name=f"column{i}";(src/name).write_bytes(raw)
            cols.append({"source":name,"received":name,"width":arr.itemsize,"sha256":sha(raw)})
        plan={"rows":n,"mask":{"path":"mask","sha256":sha(mb)},"columns":cols}
        candidates,receipt=select(x,mask,max_index_bytes=512*1024)
        for c,arr in zip(cols,candidates):(out/c["received"]).write_bytes(arr.tobytes())
        good=review(plan,src,out);assert good["matched"]
        # Actual native wrong-caller outputs, all with equal selection count.
        shifted=np.roll(mask,1);assert int(shifted.sum())==int(mask.sum())
        (out/"column0").write_bytes(x[0][shifted].tobytes())
        (out/"column1").write_bytes(candidates[0].tobytes())
        (out/"column2").write_bytes(candidates[2][::-1].tobytes())
        bad=review(plan,src,out);assert all(c["status"]=="differs" for c in bad["columns"])
        assert all((out/c["received"]).stat().st_size==good["columns"][i]["selected_rows"]*c["width"] for i,c in enumerate(cols))
        return {"numpy":np.__version__,"rows":n,"good":good,"bad":bad,"selector":receipt}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
