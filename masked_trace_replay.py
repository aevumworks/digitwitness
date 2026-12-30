"""Native masked trace against an exact zero-filled trace contract."""
import json,warnings,math
import numpy as np
from collections import Counter
from masked_trace_receipt import review
DTYPES=("bool","int8","int32","int64","uint64","float32","float64","complex64","complex128")
def make(dtype,shape):
 a=np.arange(np.prod(shape),dtype=np.int64).reshape(shape)%9
 if dtype=="bool":return (a%2)==1
 if dtype.startswith("complex"):return (a+1j*(a%5+1)).astype(dtype)
 if dtype in ("int64","uint64"):return (a+2**53+1).astype(dtype)
 return a.astype(dtype)
def values(a):
 return np.asarray(a)
def encoded(a):
 b=np.asarray(a)
 return {"dtype":str(b.dtype),"shape":list(b.shape),"values":[[float(x.real),float(x.imag)] if b.dtype.kind=="c" else (int(x) if b.dtype.kind in "iub" else float(x)) for x in b.flat]}
def trial(dtype,shape,axes,offset,mask_kind,with_out):
 a=make(dtype,shape)
 if mask_kind=="nomask":mask=np.ma.nomask
 elif mask_kind=="none":mask=np.zeros(shape,dtype=bool)
 elif mask_kind=="all":mask=np.ones(shape,dtype=bool)
 else:mask=(np.indices(shape).sum(axis=0)%3)==0
 m=np.ma.array(a,mask=mask)
 # The contract is explicitly zero-filled mathematical trace.
 filled=m.filled(0)
 ref=np.trace(filled,offset=offset,axis1=axes[0],axis2=axes[1])
 refarr=np.asarray(ref)
 # Independently enumerate the selected diagonal using Python integers/complex.
 padded=np.moveaxis(filled,axes,(-2,-1))
 rows,cols=padded.shape[-2:]
 pairs=[(i,i+offset) for i in range(rows) if 0<=i+offset<cols]
 for index in np.ndindex(padded.shape[:-2]):
    expected=sum([padded[index+(i,j)].item() for i,j in pairs])
    actual=refarr[index].item()
    assert expected==actual,(dtype,shape,axes,offset,expected,actual)
 out=np.empty_like(refarr) if with_out else None
 with warnings.catch_warnings(record=True) as ws:
  warnings.simplefilter("always")
  try:
   got=m.trace(offset=offset,axis1=axes[0],axis2=axes[1],out=out)
   g=encoded(got);r=encoded(ref)
   exact_values=np.asarray(got).shape==refarr.shape and all(x.item()==y.item() for x,y in zip(np.asarray(got).flat,refarr.flat))
   dtype_matches=g["dtype"]==r["dtype"]
   receipt_match=None
   if len(shape)==2 and dtype in ("int64","uint64","complex64","complex128"):
    as_input=lambda x: [int(x.real),int(x.imag)] if a.dtype.kind=="c" else int(x)
    plan={"dtype":dtype,"matrix":[[as_input(x) for x in row] for row in a],"mask":np.ma.getmaskarray(m).tolist(),"offset":offset}
    value=g["values"][0]
    result=review(plan,{"dtype":g["dtype"],"value":value})
    receipt_match=result["matched"]
    assert result["value_matched"]==exact_values and result["dtype_matched"]==dtype_matches
   rec={"receipt_match":receipt_match,"values_matched":exact_values,"dtype_matched":dtype_matches,"out_is_result":None if out is None else got is out,
        "out_values_matched":None if out is None else all(x.item()==y.item() for x,y in zip(out.flat,refarr.flat)),"warnings":sorted(set(type(w.message).__name__ for w in ws))}
  except (TypeError,ValueError) as e:rec={"error":type(e).__name__}
 # Explicit zero-filled native control, no fallback retry of operations.
 out2=np.empty_like(refarr) if with_out else None
 ctrl=np.trace(filled,offset=offset,axis1=axes[0],axis2=axes[1],out=out2)
 assert encoded(ctrl)==encoded(ref) and (out2 is None or ctrl is out2)
 if rec.get("receipt_match") is not None:
    control_encoded=encoded(ctrl)
    assert review(plan,{"dtype":control_encoded["dtype"],"value":control_encoded["values"][0]})["matched"]
 return rec
def main():
 out={}
 for dtype in DTYPES:
  for shape,axes in (((3,4),(0,1)),((2,3,4),(1,2)),((3,2,4),(0,2))):
   for offset in (-1,0,1):
    for mask in ("nomask","none","partial","all"):
     for use_out in (False,True):
      key=f"{dtype}:{shape}:{axes}:{offset}:{mask}:{use_out}"
      out[key]=trial(dtype,shape,axes,offset,mask,use_out)
 summary={}
 for dtype in DTYPES:
    rows=[v for k,v in out.items() if k.startswith(dtype+":")]
    summary[dtype]={"cases":len(rows),"values_matched":sum(v.get("values_matched",False) for v in rows),
        "dtype_matched":sum(v.get("dtype_matched",False) for v in rows),
        "out_identity":sum(v.get("out_is_result") is True for v in rows),"out_values_matched":sum(v.get("out_values_matched") is True for v in rows),
        "complete_matches":sum(v.get("values_matched",False) and v.get("dtype_matched",False) and v.get("out_is_result") is not False and v.get("out_values_matched") is not False for v in rows),
        "receipt_cases":sum(v.get("receipt_match") is not None for v in rows),
        "receipt_matches":sum(v.get("receipt_match") is True for v in rows)}
 print(json.dumps({"numpy":np.__version__,"cases":len(out),"summary":summary},sort_keys=True,indent=2))
if __name__=="__main__":main()
