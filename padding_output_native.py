"""Native ONNX Attention output checks for explicit padded batches."""
from fractions import Fraction
import json
import sys
import numpy as np
import onnx
from onnx import helper,TensorProto
from onnx.reference import ReferenceEvaluator
from padding_output_receipt import review


def execute(sequences,masks):
    n=len(sequences[0]);b=len(sequences);shape=[b,1,n,2]
    inputs=[helper.make_tensor_value_info(name,TensorProto.FLOAT,shape) for name in ("Q","K","V")]
    inputs.append(helper.make_tensor_value_info("M",TensorProto.BOOL,[b,1,1,n]))
    out=helper.make_tensor_value_info("Y",TensorProto.FLOAT,shape)
    model=helper.make_model(helper.make_graph([helper.make_node("Attention",["Q","K","V","M"],["Y"])],
        "invented",inputs,[out]),opset_imports=[helper.make_opsetid("",23)])
    onnx.checker.check_model(model)
    z=np.zeros(shape,dtype=np.float32)
    vals=np.array([[[t,2*t+1] for t in row] for row in sequences],dtype=np.float32).reshape(shape)
    data=ReferenceEvaluator(model).run(None,{"Q":z,"K":z,"V":vals,
          "M":np.array(masks,dtype=bool).reshape(b,1,1,n)})[0][:,0]
    # Zero Q/K means each output is the exact mean of allowed value rows.
    for i in range(b):
        allowed=[t for t,a in zip(sequences[i],masks[i]) if a]
        mean=Fraction(sum(allowed),len(allowed))
        for row in data[i]:
            assert abs(float(row[0])-float(mean))<=0.0001
            assert abs(float(row[1])-float(2*mean+1))<=0.0001
    return [[[format(float(v),".9g") for v in row] for row in sample] for sample in data]


def run(n,side,mode,demo=False):
    active=[[0,5],[0,2,8]]
    positions=[]
    for row in active:
        size=len(row)
        if side=="left":pos=list(range(n-size,n))
        elif side=="right":pos=list(range(size))
        else:pos=[0,n-1] if size==2 else [0,n//2,n-1]
        positions.append(pos)
    padded=[];masks=[]
    for row,pos in zip(active,positions):
        values=[0]*n;mask=[0]*n
        for i,v in zip(pos,row):values[i]=v;mask[i]=1
        padded.append(values);masks.append(mask)
    applied=(masks if mode in ("correct","swapped") else [[1]*n for _ in padded] if mode=="ignored"
             else [[int(x!=0) for x in row] for row in padded])
    batch=execute(padded,applied)
    if mode=="swapped":batch=batch[::-1]
    plan={"atol":"0.0001","features":2,"rows":[]}
    obs={"standalone":[],"batch":[]}
    for i,ident in enumerate(("a","b")):
        plan["rows"].append({"id":ident,"tokens":padded[i],"mask":masks[i]})
        obs["standalone"].append({"id":ident,"tokens":active[i],
            "vectors":execute([active[i]],[[1]*len(active[i])])[0]})
        # This is the requested mask, not a dishonest claim of a measured
        # internal mask; applied mask is an explicit synthetic control.
        obs["batch"].append({"id":ident,"tokens":padded[i],"requested_mask":masks[i],"vectors":batch[i]})
    result=review(plan,obs)
    assert result["matched"]==(mode=="correct")
    if demo:return plan,obs
    return {"width":n,"side":side,"mode":mode,"matched":result["matched"],
            "statuses":[r["status"] for r in result["rows"]],
            "first_changed":[r["first_changed"] for r in result["rows"]]}


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        observations={}
        for mode in ("correct","ignored","id-derived","swapped"):
            plan,actual=run(6,"left",mode,demo=True)
            observations[mode]=actual
        print(json.dumps({"plan":plan,"observations":observations},sort_keys=True,indent=2))
    elif not sys.argv[1:]:
        print(json.dumps({"onnx":onnx.__version__,"numpy":np.__version__,"cases":[
            run(n,side,mode) for n in (4,6,8) for side in ("left","right","sparse")
            for mode in ("correct","ignored","id-derived","swapped")]},sort_keys=True,indent=2))
    else:raise SystemExit("unknown argument")
