"""Actual ONNX checker, reference evaluator and CPU runtime on fictional strings."""
import json
import numpy as np
import onnx
import onnxruntime as ort
from onnx import TensorProto as T,helper as h
from onnx.reference import ReferenceEvaluator
from string_tensor_receipt import review

LONG="long中文😀"
def model(op,ins,outshape,attrs):
    node=h.make_node(op,[x[0] for x in ins],["Z"],**attrs)
    graph=h.make_graph([node],"fixture",[h.make_tensor_value_info(*x) for x in ins],[h.make_tensor_value_info("Z",T.STRING,outshape)])
    m=h.make_model(graph,opset_imports=[h.make_opsetid("",18)],ir_version=10)
    onnx.checker.check_model(m,full_check=True)
    return m

def replay():
    ort.disable_telemetry_events()
    options=ort.SessionOptions();options.intra_op_num_threads=1;options.inter_op_num_threads=1
    ops=[
        ("Where",[("C",T.BOOL,[2]),("X",T.STRING,[2]),("Y",T.STRING,[2])],[2],{},[LONG,"B"]),
        ("ScatterElements",[("X",T.STRING,[2]),("I",T.INT64,[1]),("Y",T.STRING,[1])],[2],{"axis":0},["A",LONG]),
        ("ScatterND",[("X",T.STRING,[2]),("I",T.INT64,[1,1]),("Y",T.STRING,[1])],[2],{},["A",LONG]),
        ("Pad",[("X",T.STRING,[2]),("P",T.INT64,[2])],[4],{"mode":"constant"},["","A","B",""]),
        ("PadExplicit",[("X",T.STRING,[2]),("P",T.INT64,[2]),("V",T.STRING,[])],[4],{"mode":"constant"},["","A","B",""]),
    ]
    results=[]
    for op,inputs,shape,attrs,wanted in ops:
        m=model("Pad" if op.startswith("Pad") else op,inputs,shape,attrs)
        try:session=ort.InferenceSession(m.SerializeToString(),sess_options=options,providers=["CPUExecutionProvider"])
        except ort.capi.onnxruntime_pybind11_state.NotImplemented:session=None
        for rep in ("narrow","object","wide"):
            dtype=object if rep=="object" else "<U1" if rep=="narrow" else "<U20"
            feeds={"X":np.array(["A","B"],dtype=dtype)}
            y=np.array([LONG,"new"],dtype=object if rep=="object" else "<U20")
            if op=="Where":feeds.update(C=np.array([False,True]),Y=y)
            elif op.startswith("Pad"):
                feeds["P"]=np.array([1,1],dtype=np.int64)
                if op=="PadExplicit":feeds["V"]=np.array("",dtype=object)
            else:feeds.update(I=np.array([1] if op=="ScatterElements" else [[1]],dtype=np.int64),Y=y[:1])
            expected={"shape":shape,"values":wanted}
            for name,runner in (("reference",ReferenceEvaluator(m)),("cpu",session)):
                if runner is None:
                    results.append({"op":op,"representation":rep,"engine":name,"status":"unavailable"})
                    continue
                arr=runner.run(None,feeds)[0]
                flat=[v.item() if isinstance(v,np.generic) else v for v in arr.ravel(order="C")]
                result=review(expected,{"shape":list(arr.shape),"values":flat})
                results.append({"op":op,"representation":rep,"engine":name,"status":"match" if result["matched"] else "different","receipt":result})
    return {"onnx":onnx.__version__,"onnxruntime":ort.__version__,"cases":results}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
