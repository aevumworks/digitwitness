"""Export actual pandas joined CSVs and independently verify source pair IDs."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path

def replay():
    import pandas as pd
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)/"数据 连接";root.mkdir()
        left=root/"left.csv";right=root/"right.csv";output=root/"observed.csv"
        left.write_bytes("left_id,customer,end\r\n左1,ann,<NULL>\r\n左2,ann,001\r\n左3,bob,<NULL>\r\n左4,new,002\r\n".encode())
        right.write_bytes("right_id,customer,end\r\n右1,ann,<NULL>\r\n右2,ann,001\r\n右3,bob,002\r\n右4,ann,<NULL>\r\n".encode())
        pins={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in (left,right)}
        def load(p):
            df=pd.read_csv(p,dtype=object,keep_default_na=False)
            df["end"]=df["end"].map(lambda s:None if s=="<NULL>" else s)
            return df
        l,r=load(left),load(right)
        script=Path(__file__).resolve().parent/"csv_left_join_review.py"
        base=[sys.executable,"-S","-B",str(script),str(left),str(right),str(output),"--left-sha256",pins[left],"--right-sha256",pins[right],"--key","customer","--key","end","--null-token","<NULL>","--null-policy","match"]
        rows=[]
        for route in ("left-join","inner-join","left-merge"):
            if route=="left-merge":out=l.merge(r,on=["customer","end"],how="left")
            else:out=l.join(r.set_index(["customer","end"]),on=["customer","end"],how="inner" if route=="inner-join" else "left")
            out.to_csv(output,index=False,na_rep="<NULL>",lineterminator="\r\n")
            raw=output.read_bytes()
            run=subprocess.run(base+(["--inner"] if route=="inner-join" else []),capture_output=True,text=True,timeout=10)
            result=json.loads(run.stdout)
            for k,digest in (("left_sha256",pins[left]),("right_sha256",pins[right]),("observed_sha256",hashlib.sha256(raw).hexdigest())):
                if result.pop(k)!=digest:raise AssertionError("digest")
            if any(hashlib.sha256(p.read_bytes()).hexdigest()!=v for p,v in pins.items()) or output.read_bytes()!=raw:raise AssertionError("CSV changed")
            rows.append({"route":route,"exit":run.returncode,"report":result,"inputs_unchanged":True})
        return {"pandas":pd.__version__,"rows":rows}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True))
