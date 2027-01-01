"""Native fixed-width bitstring outcomes using ordinary integer fixtures."""
import json
import numpy as np
from bit_width_receipt import encode
def replay():
    rows=[]
    for value in [-256,-255,-128,-127,-2,-1,0,1,2,127,128,255,256]:
      for width in [-2,-1,0,1,2,7,8,9]:
        try:expected=encode(value,width,'numpy_mixed')
        except ValueError:expected=None
        try:actual=np.binary_repr(value,width)
        except ValueError:actual=None
        rows.append({'value':value,'width':width,'expected':expected,'native':actual,'matches':actual==expected})
    return {'numpy':np.__version__,'rows':rows}
if __name__=='__main__':print(json.dumps(replay(),indent=2))
