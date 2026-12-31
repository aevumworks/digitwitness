"""Native ONNX graph prefixing over tiny synthetic scalar If graphs."""
import itertools,json
import numpy as np
import onnx
from onnx import helper,TensorProto,compose
from onnx.reference import ReferenceEvaluator
from onnx_branch_binding_receipt import expected,review

def make(plan,renamed=False):
    prefix=plan["prefix"] if renamed else ""
    nprefix=prefix if plan["rename_nodes"] else ""
    def vi(n):return helper.make_tensor_value_info(n,TensorProto.INT64,[])
    branch=[]
    for label,key in (("yes","then"),("no","else")):
        output=prefix+label+"_result"
        node=helper.make_node("Sub",[prefix+k for k in plan[key]],[output],name=nprefix+label+"_sub")
        branch.append(helper.make_graph([node],label,[],[vi(output)]))
    node=helper.make_node("If",[prefix+"cond"],[prefix+"out"],name=nprefix+"outer",then_branch=branch[0],else_branch=branch[1])
    graph=helper.make_graph([node],"main",[helper.make_tensor_value_info(prefix+"cond",TensorProto.BOOL,[])]+[vi(prefix+k) for k in plan["inputs"]],
                            [vi(prefix+"out")],initializer=[helper.make_tensor(prefix+k,TensorProto.INT64,[],[v]) for k,v in plan["initializers"].items()])
    return helper.make_model(graph,ir_version=9,opset_imports=[helper.make_opsetid("",18)])

def execute(m,plan,prefix):
    e=ReferenceEvaluator(m);out=[]
    for cond in (True,False):
        inputs={prefix+k:np.array(v,np.int64) for k,v in plan["inputs"].items()}
        inputs[prefix+"cond"]=np.array(cond)
        out.append(int(e.run(None,inputs)[0].item()))
    return out

def capture(m,plan):
    node=m.graph.node[0];a=helper.get_node_attr_value(node,"then_branch").node[0];b=helper.get_node_attr_value(node,"else_branch").node[0]
    result=None
    try:onnx.checker.check_model(m,full_check=True);valid=True
    except onnx.checker.ValidationError:valid=False
    if valid:result=execute(m,plan,plan["prefix"])
    return dict(input_names=[x.name for x in m.graph.input],initializer_names=[x.name for x in m.graph.initializer],
                then_inputs=list(a.input),else_inputs=list(b.input),node_names=[node.name,a.name,b.name],checker=valid,results=result)

def run():
    counts={};examples=[];semantic_examples=[]
    for collision,prefix,rename,reverse,values in itertools.product((False,True),("p_","q_"),(False,True),(False,True),((2,7),(9,-4),(0,8))):
        init={"p_x":7,"p_y":2} if collision else {"a":7,"b":2}
        then=list(init);els=["x","y"]
        if reverse:then=then[::-1];els=els[::-1]
        p=dict(inputs=dict(zip(("x","y"),values)),initializers=init,then=then,**{"else":els},prefix=prefix,rename_nodes=rename)
        original=make(p);onnx.checker.check_model(original,full_check=True)
        assert execute(original,p,"")==expected(p)["results"]
        m=compose.add_prefix(original,prefix,rename_nodes=rename)
        obs=capture(m,p);r=review(p,obs)
        key=f"{'overlap' if collision and prefix=='p_' else 'distinct'}/rename_nodes={rename}"
        c=counts.setdefault(key,dict(cases=0,checker_pass=0,receipt_pass=0,semantic_change=0,role_change=0,explicit_control_pass=0))
        c["cases"]+=1;c["checker_pass"]+=obs["checker"];c["receipt_pass"]+=r["matched"]
        c["semantic_change"]+=obs["checker"] and obs["results"]!=r["expected_results"]
        c["role_change"]+=bool(r["changed_roles"])
        controlled=capture(make(p,renamed=True),p)
        c["explicit_control_pass"]+=review(p,controlled)["matched"]
        if not r["matched"] and len(examples)<4:examples.append(dict(plan=p,observed=obs,receipt=r))
        if obs["checker"] and obs["results"]!=r["expected_results"] and len(semantic_examples)<6:
            semantic_examples.append(dict(plan=p,observed=obs,receipt=r))
    return dict(onnx=onnx.__version__,counts=counts,examples=examples,semantic_examples=semantic_examples)
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
