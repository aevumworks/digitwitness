"""Native ONNX STRING operator semantic replay, with exact UTF-8 text receipts."""
import json,itertools
from collections import Counter
import numpy as np
import onnx
from onnx import TensorProto as T,helper as h
from onnx.reference import ReferenceEvaluator
from string_tensor_receipt import review

def build(op,explicit=False):
    def vi(n,t,s):return h.make_tensor_value_info(n,t,s)
    if op=='Where':
        ins=[vi('c',T.BOOL,[2]),vi('x',T.STRING,[2]),vi('y',T.STRING,[2])];node=h.make_node(op,['c','x','y'],['z']);shape=[2]
    elif op in ('ScatterElements','ScatterND'):
        ins=[vi('x',T.STRING,[2]),vi('i',T.INT64,[1] if op=='ScatterElements' else [1,1]),vi('u',T.STRING,[1])];node=h.make_node(op,['x','i','u'],['z']);shape=[2]
    else:
        ins=[vi('x',T.STRING,[2]),vi('p',T.INT64,[2])];names=['x','p'];shape=[4]
        if explicit:ins.append(vi('v',T.STRING,[]));names.append('v')
        node=h.make_node(op,names,['z'],mode='constant')
    model=h.make_model_gen_version(h.make_graph([node],op,ins,[vi('z',T.STRING,shape)]),opset_imports=[h.make_opsetid('',21)])
    onnx.checker.check_model(model,full_check=True)
    return ReferenceEvaluator(model),shape

def arr(text,kind):
    if kind=='bytes':return np.array([v.encode('utf8') for v in text],dtype='S')
    return np.array(text,dtype='U' if kind=='unicode' else object)

def actual(a):
    values=[]
    for x in a.reshape(-1).tolist():
        if type(x) is bytes:x=x.decode('utf8','strict')
        values.append(x)
    return {'shape':list(a.shape),'values':values}

def fixtures(op,explicit,shape):
    for (x,new),kind in itertools.product(((('a','b'),'longword'),(('é','中'),'中文甲'),(('😀','z'),'😀🧪😀'),(('',''),'abc')),('unicode','bytes','object')):
        feed={'x':arr(x,kind)}
        if op=='Where':feed.update(c=np.array([True,False],dtype=bool),y=arr(('keep',new),kind));want=[x[0],new]
        elif op in ('ScatterElements','ScatterND'):
            feed.update(i=np.array([1] if op=='ScatterElements' else [[1]],dtype=np.int64),u=arr((new,),kind));want=[x[0],new]
        else:
            feed['p']=np.array([1,1],dtype=np.int64);want=['',*x,'']
            if explicit:feed['v']=arr(('',),kind).reshape(())
        wanted={'shape':shape,'values':want};mode=op+('/explicit' if explicit else '/default' if op=='Pad' else '')+'/'+kind
        yield mode,feed,wanted

def run():
    counts=Counter();examples={};models={}
    for op in ('Where','ScatterElements','ScatterND','Pad'):
        for explicit in ((False,True) if op=='Pad' else (False,)):
            models[op,explicit]=build(op,explicit)
    for (op,explicit),(ref,shape) in models.items():
        for mode,feed,wanted in fixtures(op,explicit,shape):
            try:
                got=actual(ref.run(None,feed)[0]);rep=review(wanted,got);state='match' if rep['matched'] else 'different'
                if state!='match':examples.setdefault(mode,{'expected':wanted,'observed':got})
            except (ValueError,TypeError,RuntimeError,UnicodeError) as e:state='rejected';examples.setdefault(mode,{'exception_type':type(e).__name__})
            counts[mode+'/'+state]+=1
    return {'onnx':onnx.__version__,'numpy':np.__version__,'opset':21,'checker_approved_graphs':len(models),'trials':sum(counts.values()),'counts':dict(counts),'examples':examples}
if __name__=='__main__':print(json.dumps(run(),ensure_ascii=False,sort_keys=True,indent=2))
