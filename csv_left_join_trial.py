"""Dependency-free CLI trial on actual synthetic UTF-8 CSVs."""
import csv,hashlib,json,subprocess,sys,tempfile
from pathlib import Path

def replay():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)/"连接 检查";root.mkdir()
        left=root/"左.csv";right=root/"右.csv";out=root/"输出.csv"
        def write(p,header,rows):
            with p.open("w",encoding="utf-8-sig",newline="") as f:
                w=csv.writer(f);w.writerow(header);w.writerows(rows)
        write(left,["left_id","key","type"],[["左1","001","<NULL>"],["左2","001",""],["左3","1","<NULL>"],["左4","猫,鸟","a\nb"]])
        write(right,["right_id","key","type"],[["右1","001","<NULL>"],["右2","001","<NULL>"],["右3","001",""],["右4","猫,鸟","a\nb"]])
        a,b=(hashlib.sha256(p.read_bytes()).hexdigest() for p in (left,right))
        oracle=[["左1","右1"],["左1","右2"],["左2","右3"],["左3","<NULL>"],["左4","右4"]]
        script=Path(__file__).resolve().parent/"csv_left_join_review.py"
        base=[sys.executable,"-S","-B",str(script),str(left),str(right),str(out),"--left-sha256",a,"--right-sha256",b,"--key","key","--key","type","--null-token","<NULL>","--null-policy","match"]
        rows=[]
        for name,values,policy,stale,header in (
            ("exact",oracle,"match",False,["left_id","right_id"]),
            ("reordered",oracle[::-1],"match",False,["left_id","right_id"]),
            ("same-count-wrong",oracle[:-1]+[["左4","右3"]],"match",False,["left_id","right_id"]),
            ("missing-duplicate",oracle[:1]+oracle[2:],"match",False,["left_id","right_id"]),
            ("empty-conflated",oracle[:2]+[["左2","右1"]]+oracle[3:],"match",False,["left_id","right_id"]),
            ("numeric-coercion",oracle[:3]+[["左3","右1"]]+oracle[4:],"match",False,["left_id","right_id"]),
            ("null-never",[["左1","<NULL>"],["左2","右3"],["左3","<NULL>"],["左4","右4"]],"never",False,["left_id","right_id"]),
            ("stale-pin",oracle,"match",True,["left_id","right_id"]),
            ("ambiguous-header",oracle,"match",False,["left_id","left_id"]),
        ):
            write(out,header,values)
            original=out.read_bytes()
            cmd=base.copy();cmd[-1]=policy
            if stale:cmd[cmd.index("--left-sha256")+1]="0"*64
            run=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
            report=json.loads(run.stdout) if run.stdout else None
            if report:
                for key,digest in (("left_sha256",a),("right_sha256",b),("observed_sha256",hashlib.sha256(original).hexdigest())):
                    if report.pop(key)!=digest:raise AssertionError("CSV digest mismatch")
            if hashlib.sha256(left.read_bytes()).hexdigest()!=a or hashlib.sha256(right.read_bytes()).hexdigest()!=b or out.read_bytes()!=original:raise AssertionError("input changed")
            rows.append({"name":name,"exit":run.returncode,"report":report,"inputs_unchanged":True})
        return {"rows":rows}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True))
