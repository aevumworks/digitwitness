import numpy as np
import json,hashlib
from fractions import Fraction
def canonical(x):
    z=np.array(x,dtype='<c16',copy=True);v=z.view('<f8');v[v==0]=0;return hashlib.sha256(z.tobytes()).hexdigest()
def digest(x):return hashlib.sha256(np.asarray(x,dtype='<c16').tobytes()).hexdigest()
pairs=[]
for n in range(2,65,2):
    x=np.zeros(n,dtype=np.float64);x[0]=1
    y=np.zeros(n+1,dtype=np.float64);y[0]=1
    a=np.fft.rfft(x);b=np.fft.rfft(y)
    default=np.fft.irfft(b);correct=np.fft.irfft(b,n=n+1)
    pairs.append(dict(even=n,odd=n+1,bins=len(b),equal_bytes=digest(a)==digest(b),canonical_equal=canonical(a)==canonical(b),same_numeric=bool(np.array_equal(a,b)),default_len=len(default),explicit_len=len(correct),default_roundtrip=bool(np.array_equal(np.fft.rfft(default),b)),tolerance_roundtrip=bool(np.allclose(np.fft.rfft(default),b,rtol=0,atol=1e-14)),explicit_max_error=float(np.max(np.abs(correct-y)))))
    assert np.array_equal(a,b) and len(default)==n and len(correct)==n+1 and np.allclose(correct,y,rtol=0,atol=1e-14)
    for sr in (8000,48000):
        assert np.allclose(np.fft.rfftfreq(n,1/sr),[float(Fraction(k*sr,n)) for k in range(len(a))])
        assert np.allclose(np.fft.rfftfreq(n+1,1/sr),[float(Fraction(k*sr,n+1)) for k in range(len(b))])
normalizations=[]
for n in (4,5):
    signal=np.zeros(n);signal[1]=1
    for f in ('backward','forward','ortho'):
        z=np.fft.rfft(signal,norm=f)
        for inv in ('backward','forward','ortho'):
            restored=np.fft.irfft(z,n=n,norm=inv)
            err=float(np.max(np.abs(restored-signal)))
            normalizations.append(dict(n=n,forward=f,inverse=inv,error=err))
            assert (err<1e-14)==(f==inv)
shifted=np.array([0.,1,0,0,0]);z=np.fft.rfft(shifted)
assert np.allclose(np.fft.irfft(z,n=5),shifted,rtol=0,atol=1e-14)
print(json.dumps(dict(version=np.__version__,pairs=pairs,normalizations=normalizations,shifted_wrong_default=np.fft.irfft(z).tolist(),pair4_grid_8000=[np.fft.rfftfreq(n,1/8000).tolist() for n in (4,5)]),sort_keys=True,indent=2))
