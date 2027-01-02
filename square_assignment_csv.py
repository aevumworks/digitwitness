"""Read a pinned integer-cost CSV, solve exactly, and independently certify delivered pairs."""
import argparse,csv,hashlib,io,json,os,re,tempfile
from pathlib import Path
from assignment_solver import solve
from square_assignment_exact import matrix,certify,review
from maxflow_certificate import unique

LIMIT=4*1024*1024
INTEGER=re.compile(r"(?:0|-?[1-9][0-9]{0,18})\Z")

def read_bytes(path,pin=None):
    with Path(path).open("rb") as f:b=f.read(LIMIT+1)
    if len(b)>LIMIT or (pin is not None and hashlib.sha256(b).hexdigest()!=pin):
        raise ValueError("budget or approved source pin")
    return b

def rows(raw):
    return list(csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True))

def parse_matrix(raw):
    r=rows(raw)
    if not r or not r[0] or r[0][0]!="task" or not 2<=len(r[0])<=65 or len(r)!=len(r[0]):
        raise ValueError("task header and complete square roster required")
    cols=r[0][1:];rs=[];costs=[]
    for row in r[1:]:
        if len(row)!=len(r[0]) or any(not INTEGER.fullmatch(x) for x in row[1:]):
            raise ValueError("canonical integer cells required")
        rs.append(row[0]);costs.append([int(x) for x in row[1:]])
    p=dict(rows=rs,columns=cols,costs=costs);matrix(p);return p

def solve_plan(p):
    rs,cols,a=matrix(p)
    graph=dict(tasks=rs,workers=dict.fromkeys(cols,1),eligible=[dict(task=r,worker=c,cost=a[i][j])
            for i,r in enumerate(rs) for j,c in enumerate(cols)])
    s=solve(graph)
    return certify(p,s["assignment"])

def records(p,cert):
    if not review(p,cert)["accepted"]:raise ValueError("certificate not accepted")
    rs,cols,a=matrix(p);colpos={c:i for i,c in enumerate(cols)}
    return [["task","worker","cost"]]+[[r,cert["pairs"][r],str(a[i][colpos[cert["pairs"][r]]])] for i,r in enumerate(rs)]

def csv_bytes(records):
    out=io.StringIO(newline="");w=csv.writer(out,lineterminator="\r\n");w.writerows(records);return out.getvalue().encode("utf-8")

def publish(path,data):
    path=Path(path)
    if os.path.lexists(path):raise ValueError("destination exists")
    with tempfile.TemporaryDirectory(dir=path.parent,prefix=".assignment-csv-") as td:
        stage=Path(td)/"data"
        with stage.open("xb") as f:
            f.write(data);f.flush();os.fsync(f.fileno())
        os.link(stage,path)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["solve","export","check"])
    p.add_argument("matrix",type=Path);p.add_argument("certificate",type=Path);p.add_argument("delivery",type=Path,nargs="?")
    p.add_argument("--sha256",required=True);a=p.parse_args()
    try:
        plan=parse_matrix(read_bytes(a.matrix,a.sha256))
        if a.action=="solve":
            if a.delivery is not None:raise ValueError("unexpected delivery argument")
            cert=solve_plan(plan);publish(a.certificate,(json.dumps(cert,ensure_ascii=True,sort_keys=True,indent=2)+"\n").encode())
        else:
            if a.delivery is None:raise ValueError("delivery required")
            cert=json.loads(read_bytes(a.certificate),object_pairs_hook=unique)
            approved=records(plan,cert)
            if a.action=="export":publish(a.delivery,csv_bytes(approved))
            elif rows(read_bytes(a.delivery))!=approved:
                print(json.dumps({"accepted":False,"error":"delivered rows differ"}));return 1
        r=review(plan,cert)
    except (OSError,ValueError,TypeError,KeyError,RuntimeError,csv.Error):
        print(json.dumps({"accepted":False,"error":"invalid, unapproved or unavailable evidence"}));return 2
    print(json.dumps(dict(accepted=r["accepted"],exact_cost=str(r["exact_cost"]),assignments=len(cert["pairs"])),sort_keys=True))
    return int(not r["accepted"])
if __name__=="__main__":raise SystemExit(main())
