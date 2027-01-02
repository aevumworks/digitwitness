"""Actual local CPU quantized pooling in generated small ONNX graphs."""
import json,sys,tempfile
from pathlib import Path
import cv2,onnx,onnxruntime as ort,numpy as np
from onnx import helper as h,TensorProto as T,numpy_helper as nh
from quant_pool_layout_receipt import expected,review

def replay(example=False):
    ort.disable_telemetry_events();cv2.ocl.setUseOpenCL(False);cv2.setNumThreads(1);rows=[];first=None
    opts=ort.SessionOptions();opts.intra_op_num_threads=1;opts.inter_op_num_threads=1
    with tempfile.TemporaryDirectory() as d:
      for n,hh,w,c in [(1,2,2,2),(1,3,3,3),(2,2,2,2),(2,3,3,3)]:
       for layout in ("NCHW","NHWC"):
        shape=[n,c,hh,w] if layout=="NCHW" else [n,hh,w,c]
        for pattern in ("ramp","channel"):
         image=np.zeros((n,hh,w,c),dtype=np.uint8)
         if pattern=="ramp":image=np.arange(image.size,dtype=np.uint8).reshape(image.shape)+1
         else:
            for b in range(n):
             for ch in range(c):image[b,:,:,ch]=17+30*ch+4*b
         x=image.transpose(0,3,1,2).copy() if layout=="NCHW" else image
         data={"shape":shape,"values":x.reshape(-1).tolist(),"layout":layout}
         outshape,want=expected(**data)
         for op in ("QLinearGlobalAveragePool","QLinearAveragePool"):
            kw={"channels_last":int(layout=="NHWC"),"domain":"com.microsoft"}
            if op=="QLinearAveragePool":kw.update(kernel_shape=[hh,w],strides=[1,1],pads=[0,0,0,0])
            node=h.make_node(op,["X","xs","xz","ys","yz"],["Y"],**kw)
            ini=[nh.from_array(np.array(v,dtype=t),name) for v,t,name in [(0.5,np.float32,"xs"),(0,np.uint8,"xz"),(0.5,np.float32,"ys"),(0,np.uint8,"yz")]]
            graph=h.make_graph([node],"fixture",[h.make_tensor_value_info("X",T.UINT8,shape)],[h.make_tensor_value_info("Y",T.UINT8,outshape)],initializer=ini)
            model=h.make_model(graph,opset_imports=[h.make_opsetid("",17),h.make_opsetid("com.microsoft",1)],ir_version=10)
            onnx.checker.check_model(model);p=Path(d)/"generated.onnx";onnx.save(model,p)
            ort_out=ort.InferenceSession(str(p),sess_options=opts,providers=["CPUExecutionProvider"]).run(None,{"X":x})[0]
            ref=review(**data,observed_shape=list(ort_out.shape),observed_values=ort_out.reshape(-1).tolist())
            net=cv2.dnn.readNetFromONNX(str(p));net.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV);net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU);net.setInput(x)
            native=net.forward();flat=native.reshape(-1).tolist()
            if not all(float(v).is_integer() and 0<=v<=255 for v in flat):raise ValueError("out-of-scope noninteger result")
            dest={"observed_shape":list(native.shape),"observed_values":[int(v) for v in flat]}
            result=review(**data,**dest)
            rows.append({"logical_shape":[n,hh,w,c],"layout":layout,"pattern":pattern,"op":op,"ort_matches":ref["matches"],"native_shape":dest["observed_shape"],"native_values":dest["observed_values"],**result})
            if first is None and not result["matches"]:first={**data,**dest}
    return first if example else {"opencv":cv2.__version__,"onnx":onnx.__version__,"onnxruntime":ort.__version__,"numpy":np.__version__,"opencl_enabled":bool(cv2.ocl.useOpenCL()),"rows":rows}
if __name__=="__main__":print(json.dumps(replay("--example" in sys.argv),indent=2))
