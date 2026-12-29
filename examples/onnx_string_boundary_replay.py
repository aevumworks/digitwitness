"""Native identity graph isolates StringData, NumPy and runtime boundaries."""
import json
import numpy as np
import onnx
import onnxruntime as ort
from onnx import TensorProto as T,helper as h,numpy_helper
from onnx.reference import ReferenceEvaluator
from string_tensor_receipt import review
from onnx_inline_string_tensor import object_feed,decode_inline_strings

VALUES=["","0","a\x00b","a\x00","\x00lead","中文😀","e\u0301","é","  "]
APPROVED={"shape":[len(VALUES)],"values":VALUES}


def summarize(stage,arr):
    actual={"shape":list(arr.shape),"values":arr.ravel(order="C").tolist()}
    return {"stage":stage,"receipt":review(APPROVED,actual)}


def replay():
    ort.disable_telemetry_events()
    s=ort.SessionOptions();s.intra_op_num_threads=1;s.inter_op_num_threads=1
    x=h.make_tensor_value_info("X",T.STRING,[len(VALUES)])
    z=h.make_tensor_value_info("Z",T.STRING,[len(VALUES)])
    results=[]
    for rep in ("object","fixed-unicode","inline"):
        if rep=="object":a=object_feed(APPROVED)
        elif rep=="fixed-unicode":a=np.array(VALUES,dtype="<U20")
        else:a=object_feed(APPROVED)
        if rep=="inline":
            tensor=numpy_helper.from_array(a,"X")
            m=h.make_model(h.make_graph([h.make_node("Identity",["X"],["Z"])],"fixture",[],[z],initializer=[tensor]),opset_imports=[h.make_opsetid("",18)],ir_version=10)
            encoded=m.SerializeToString()
            roundtrip=onnx.load_model_from_string(encoded).graph.initializer[0]
            results.append({"stage":"inline_raw_utf8","receipt":review(APPROVED,decode_inline_strings(roundtrip))})
            results.append(summarize("inline_numpy_helper",numpy_helper.to_array(roundtrip)))
            feeds={}
        else:
            m=h.make_model(h.make_graph([h.make_node("Identity",["X"],["Z"])],"fixture",[x],[z]),opset_imports=[h.make_opsetid("",18)],ir_version=10)
            encoded=m.SerializeToString()
            results.append(summarize(rep+"_input",a));feeds={"X":a}
        onnx.checker.check_model(m,full_check=True)
        reference=ReferenceEvaluator(m).run(None,feeds)[0]
        cpu=ort.InferenceSession(encoded,sess_options=s,providers=["CPUExecutionProvider"]).run(None,feeds)[0]
        results.append(summarize(rep+"_reference",reference));results.append(summarize(rep+"_cpu",cpu))
    return {"onnx":onnx.__version__,"onnxruntime":ort.__version__,"cases":results}

if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
