"""Generate exact tiny diagnostic spectrum metadata/captures from native NumPy."""
import argparse,json
from pathlib import Path
import numpy as np
from sparse_slice_review import sha
def raw(x):return (json.dumps(x,sort_keys=True,indent=2)+"\n").encode()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("directory");a=p.parse_args();out=Path(a.directory)
    out.mkdir(parents=True,exist_ok=True)
    x=np.zeros(5);x[0]=1
    spectrum=np.fft.rfft(x);payload=spectrum.astype("<c16",copy=False).tobytes()
    m=dict(input_length=5,transform_length=5,axis=0,normalization="backward",sample_rate_hz=8000,encoding="complex128-le",payload_sha256=sha(payload))
    plan=raw(dict(schema="spectrum-grid-plan-v1",metadata=m))
    pin=sha(plan)
    (out/"spectrum-grid-plan.json").write_bytes(plan)
    (out/"spectrum-grid-payload.bin").write_bytes(payload)
    for route in ("explicit","default"):
        n=len(np.fft.irfft(spectrum,n=5 if route=="explicit" else None))
        capture=raw(dict(schema="spectrum-grid-capture-v1",plan_sha256=pin,metadata=m,inverse_length=n))
        (out/f"spectrum-grid-{route}.json").write_bytes(capture)
    print(pin)
if __name__=="__main__":main()
