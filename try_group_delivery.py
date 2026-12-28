"""Offline grouped CSV delivery trial. All input data is fictional."""
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parent
def encode(header,rows):
    f=io.StringIO(newline="");w=csv.writer(f,lineterminator="\r\n")
    w.writerow(header);w.writerows(rows);return f.getvalue().encode("utf8")

def trial():
    header=["id","team","period","cents"]
    rows=[("001","A","2026",10),("002","B","2026",10),("003","A","2026",20),("004","B","2026",20),
          ("005","C","2026",9223372036854775807),("006","C","2026",1),("007","D","2026",r"\N")]
    source=encode(header,rows);pin=hashlib.sha256(source).hexdigest()
    with TemporaryDirectory() as tmp:
        root=Path(tmp);approved=root/"source.csv";observed=root/"observed.csv";summary=root/"summary.csv"
        approved.write_bytes(source)
        group_args=["--group-key","team","--group-key","period","--amount","cents","--require-source-sha256",pin]
        member_args=["--identity","id",*group_args]
        cases=[]
        def run(name,script,args,expected):
            p=subprocess.run([sys.executable,"-S","-B",str(ROOT/script),*map(str,args)],cwd=root,capture_output=True,timeout=30)
            if p.returncode!=expected:raise AssertionError((name,p.returncode,p.stdout,p.stderr))
            cases.append({"case":name,"exit":p.returncode})
            return json.loads(p.stdout) if p.stdout else None
        e=run("exact_export","grouped_integer_table.py",["export",approved,*group_args,"--out",summary],0)
        # Independently declared expected values; no dependence on the export's implementation.
        expected=encode(["team","period","row_count","value_count","amount_sum"],
            [("A","2026",2,2,30),("B","2026",2,2,30),("C","2026",2,2,9223372036854775808),("D","2026",1,0,r"\N")])
        assert summary.read_bytes()==expected
        run("exact_summary","grouped_integer_table.py",["review",approved,summary,*group_args,"--require-policy-sha256",e["policy_sha256"]],0)
        wrong=root/"wrong.csv";wrong.write_bytes(expected.replace(b"9223372036854775808",b"-9223372036854775808").replace(b"1,0,\\N",b"1,0,0"))
        r=run("overflow_and_null","grouped_integer_table.py",["review",approved,wrong,*group_args],1)
        assert len(r["different_groups"])==2
        swapped=[(i,{"A":"B","B":"A"}.get(g,g),p,v) for i,g,p,v in rows]
        observed.write_bytes(encode(header,swapped))
        # Same totals can also be produced independently from the incorrect assignment.
        swap_pin=hashlib.sha256(observed.read_bytes()).hexdigest();swap_summary=root/"swap.csv"
        swap_args=group_args[:-1]+[swap_pin]
        run("wrong_members_producer","grouped_integer_table.py",["export",observed,*swap_args,"--out",swap_summary],0)
        run("wrong_members_aggregate_passes","grouped_integer_table.py",["review",approved,swap_summary,*group_args],0)
        r=run("wrong_members_detected","grouped_membership_receipt.py",[approved,observed,*member_args],1)
        assert len(r["different_rows"])==4
        observed.write_bytes(encode(header,reversed(rows)))
        run("exact_members_reordered","grouped_membership_receipt.py",[approved,observed,*member_args,"--require-policy-sha256",r["policy_sha256"]],0)
        observed.write_bytes(encode(header,rows[:-1]))
        r=run("missing_member","grouped_membership_receipt.py",[approved,observed,*member_args],1)
        assert r["missing_row_ordinals"]==[6]
        observed.write_bytes(encode(header,[*rows,rows[0]]))
        run("duplicate_member_unavailable","grouped_membership_receipt.py",[approved,observed,*member_args],2)
        run("wrong_source_pin","grouped_membership_receipt.py",[approved,observed,*member_args[:-1],"0"*64],2)
        run("existing_output_refused","grouped_integer_table.py",["export",approved,*group_args,"--out",summary],2)
        assert approved.read_bytes()==source and summary.read_bytes()==expected
    return {"cases":cases,"checks":len(cases),"source_rows":len(rows),"inputs_unchanged":True,
            "finding":"same group totals do not prove exact row membership"}
if __name__=="__main__":print(json.dumps(trial(),sort_keys=True,indent=2))
