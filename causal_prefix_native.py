"""Native ONNX Attention reference-operator controls; no model downloads."""
from fractions import Fraction
import json
import sys
import numpy as np
import onnx
from onnx import helper, TensorProto
from onnx.reference import ReferenceEvaluator
from causal_prefix_receipt import review


def run(n,p,mode,sample=False):
    inputs=[helper.make_tensor_value_info(name,TensorProto.FLOAT,[1,1,n,2])
            for name in ("Q","K","V")]
    out=helper.make_tensor_value_info("Y",TensorProto.FLOAT,[1,1,n,2])
    model=helper.make_model(helper.make_graph([
        helper.make_node("Attention",["Q","K","V"],["Y"],is_causal=int(mode!="unrestricted"))
    ],"invented",inputs,[out]),opset_imports=[helper.make_opsetid("",23)])
    onnx.checker.check_model(model)
    evaluation=ReferenceEvaluator(model)
    a=list(range(1,n+1));b=[x+(100 if i>=p else 0) for i,x in enumerate(a)]
    case={"id":"pair","base_tokens":a,"variant_tokens":b}
    plan={"atol":"0.0001","features":2,"cases":[case]}
    def observed(tokens):
        values=[[x,2*x+1] if mode!="constant" else [7,8] for x in tokens]
        z=np.zeros((1,1,n,2),dtype=np.float32)
        value=np.array(values,dtype=np.float32).reshape(1,1,n,2)
        y=evaluation.run(None,{"Q":z,"K":z,"V":value})[0][0,0]
        # Zero Q and K give exactly equal attention weights over allowed keys.
        # Verify every output cell independently as a rational average.
        for i,row in enumerate(y):
            eligible=values if mode=="unrestricted" else values[:i+1]
            for j,v in enumerate(row):
                want=Fraction(sum(r[j] for r in eligible),len(eligible))
                assert abs(float(v)-float(want))<=0.0001
        return {"tokens":tokens,"vectors":[[format(float(v),".9g") for v in row] for row in y]}
    actual={"cases":[{"id":"pair","base":observed(a),"variant":observed(b)}]}
    result,code=review(plan,actual)
    row=result["cases"][0]
    assert code=={"causal":0,"unrestricted":1,"constant":2}[mode]
    if sample:return plan,actual
    return {"length":n,"prefix":p,"mode":mode,"status":row["status"],
            "first_changed":row["first_changed"],"suffix_sensitive":row["suffix_sensitive"],
            "all_cells_match_independent_average":True}


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        modes={}
        for mode in ("causal","unrestricted","constant"):
            plan,actual=run(6,3,mode,sample=True)
            modes[mode]=actual
        print(json.dumps({"plan":plan,"observations":modes},sort_keys=True,indent=2))
        raise SystemExit(0)
    if sys.argv[1:]:raise SystemExit("unknown argument")
    print(json.dumps({"onnx":onnx.__version__,"numpy":np.__version__,"cases":[
        run(n,p,mode) for n in (4,6,8) for p in (1,n//2,n-1)
        for mode in ("causal","unrestricted","constant")]},sort_keys=True,indent=2))
