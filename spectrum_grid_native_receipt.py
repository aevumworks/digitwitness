import json,numpy as np
from hashlib import sha256
from spectrum_grid_review import review
def raw(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
counts={}
for n in range(3,66,2):
 for rate in (8000,48000):
  for norm in ('backward','forward','ortho'):
   x=np.zeros(n);x[0]=1
   spectrum=np.fft.rfft(x,norm=norm);payload=spectrum.astype('<c16',copy=False).tobytes()
   m=dict(input_length=n,transform_length=n,axis=0,normalization=norm,sample_rate_hz=rate,encoding='complex128-le',payload_sha256=sha256(payload).hexdigest())
   p=raw(dict(schema='spectrum-grid-plan-v1',metadata=m));pin=sha256(p).hexdigest()
   for route in ('explicit','default','wrong_rate','wrong_norm'):
    observed=dict(m)
    if route=='wrong_rate':observed['sample_rate_hz']=rate+1000
    if route=='wrong_norm':observed['normalization']='ortho' if norm!='ortho' else 'forward'
    inverse=np.fft.irfft(spectrum,n=None if route=='default' else n,norm=observed['normalization'])
    c=raw(dict(schema='spectrum-grid-capture-v1',plan_sha256=pin,metadata=observed,inverse_length=len(inverse)))
    result=review(p,pin,c,payload)
    assert result['matched']==(route=='explicit')
    counts.setdefault(route,[0,0]);counts[route][0]+=1;counts[route][1]+=int(result['matched'])
print(json.dumps({'numpy':np.__version__,'routes':counts},sort_keys=True))
