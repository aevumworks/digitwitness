"""Cross-engine string graph admission and exact text/shape delivery checks."""
import hashlib,json,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
import onnx,numpy as np
import onnxruntime as ort
from onnx_string_operator_replay import build,fixtures,actual
from string_tensor_receipt import review


def run():
    ort.disable_telemetry_events()
    options=ort.SessionOptions();options.intra_op_num_threads=1;options.inter_op_num_threads=1;options.log_severity_level=4
    counts=Counter();comparison=Counter();graphs={};examples={};cli_count=0
    dump=lambda x:json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf8')
    sha=lambda b:hashlib.sha256(b).hexdigest()
    with tempfile.TemporaryDirectory() as td:
        p,f=Path(td)/'expected.json',Path(td)/'observed.json'
        def classify(run,feed,wanted,engine,mode):
            nonlocal cli_count
            try:out=run(None,{k:v.copy() for k,v in feed.items()})[0]
            except Exception as e:
                examples.setdefault(engine+'/'+mode+'/execution_rejected',{'exception_type':type(e).__name__});return 'execution_rejected'
            try:got=actual(out);rep=review(wanted,got)
            except (ValueError,TypeError,UnicodeError) as e:
                examples.setdefault(engine+'/'+mode+'/capture_rejected',{'exception_type':type(e).__name__});return 'capture_rejected'
            state='match' if rep['matched'] else 'different'
            if state!='match':examples.setdefault(engine+'/'+mode+'/'+state,{'expected':wanted,'observed':got})
            approved,observed=dump(wanted),dump(got);pin=sha(approved);p.write_bytes(approved);f.write_bytes(observed)
            cli=subprocess.run([sys.executable,'-S','-B',str(Path(__file__).with_name('string_tensor_receipt.py')),str(p),str(f),'--expected-sha256',pin],capture_output=True,text=True)
            assert cli.returncode==int(not rep['matched']) and json.loads(cli.stdout)==rep and p.read_bytes()==approved and f.read_bytes()==observed
            cli_count+=1
            return state
        for op in ('Where','ScatterElements','ScatterND','Pad'):
            for explicit in ((False,True) if op=='Pad' else (False,)):
                ref,shape=build(op,explicit);raw=ref.proto_.SerializeToString(deterministic=True);label=op+('/explicit' if explicit else '/default' if op=='Pad' else '')
                graph={'sha256':sha(raw),'reference':'admitted'};graphs[label]=graph
                try:
                    sess=ort.InferenceSession(raw,sess_options=options,providers=['CPUExecutionProvider']);assert sess.get_providers()==['CPUExecutionProvider'];graph['ort_cpu']='admitted'
                except ort.capi.onnxruntime_pybind11_state.NotImplemented:
                    sess=None;graph['ort_cpu']='kernel_unavailable'
                for mode,feed,wanted in fixtures(op,explicit,shape):
                    # The cross-engine experiment is restricted to Unicode/object string arrays.
                    if mode.endswith('/bytes'):continue
                    a=classify(ref.run,feed,wanted,'reference',mode)
                    b='kernel_unavailable' if sess is None else classify(sess.run,feed,wanted,'ort_cpu',mode)
                    counts['reference/'+a]+=1;counts['ort_cpu/'+b]+=1;comparison[a+'/'+b]+=1
    return {'onnx':onnx.__version__,'numpy':np.__version__,'onnxruntime':ort.__version__,'provider':'CPUExecutionProvider','host_array_kinds':['unicode','object'],'graphs':graphs,'paired_cases':sum(comparison.values()),'counts':dict(counts),'paired_outcomes':dict(comparison),'cli_decisions':cli_count,'examples':examples}
if __name__=='__main__':print(json.dumps(run(),ensure_ascii=False,sort_keys=True,indent=2))
