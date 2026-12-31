"""Verify shortest distances and any valid predecessor witness, without imposing tie choice."""
import argparse
import hashlib
import json
from pathlib import Path
from shortest_path_receipt import distances

LIMIT=4*1024*1024
def review(graph,observed):
    expected=distances(graph);n=len(expected)
    if type(observed) is not dict or set(observed)!={"distances","predecessors"}:
        raise ValueError("distance and predecessor matrices required")
    d,p=observed["distances"],observed["predecessors"]
    for matrix in (d,p):
        if type(matrix) is not list or len(matrix)!=n or any(type(r) is not list or len(r)!=n for r in matrix):
            raise ValueError("approved square dimension required")
        if any(v is not None and type(v) is not int for r in matrix for v in r):
            raise ValueError("integer or null required")
    wrong_d=[];wrong_p=[]
    for i in range(n):
        for j in range(n):
            if d[i][j]!=expected[i][j]:wrong_d.append([i,j])
            prev=p[i][j];target=expected[i][j]
            if i==j or target is None:
                okay=prev is None
            else:
                okay=(type(prev) is int and 0<=prev<n and expected[i][prev] is not None
                      and graph[prev][j]>0 and expected[i][prev]+graph[prev][j]==target)
            if not okay:wrong_p.append([i,j])
    # Every valid edge decreases independent distance strictly when walking
    # backwards. Finite positive-cost witnesses must terminate at the source,
    # even when the library chooses different equal-cost predecessors.
    return {"match":not(wrong_d or wrong_p),"distance_match":not wrong_d,
            "predecessor_match":not wrong_p,"wrong_distance_positions":wrong_d,
            "wrong_predecessor_positions":wrong_p}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("graph",type=Path);p.add_argument("observed",type=Path);p.add_argument("--graph-sha256",required=True);a=p.parse_args()
    def read(path):
        with path.open("rb") as f:raw=f.read(LIMIT+1)
        if len(raw)>LIMIT:raise ValueError("evidence byte budget")
        return raw
    try:
        raw=read(a.graph)
        if hashlib.sha256(raw).hexdigest()!=a.graph_sha256:raise ValueError("graph pin")
        r=review(json.loads(raw),json.loads(read(a.observed)))
    except (ValueError,TypeError,OSError,RecursionError):p.exit(2,"predecessor evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["match"])
if __name__=="__main__":raise SystemExit(main())
