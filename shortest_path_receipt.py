"""Exact independent all-pairs distances for small directed integer graphs."""
import argparse
import hashlib
import heapq
import json
from pathlib import Path


def distances(graph):
    n=len(graph) if isinstance(graph,list) else 0
    if not 1<=n<=256 or any(not isinstance(row,list) or len(row)!=n for row in graph):
        raise ValueError("bounded square graph required")
    if any(type(w) is not int or not 0<=w<=10**9 for row in graph for w in row):
        raise ValueError("nonnegative bounded integer edges required")
    if any(graph[i][i]!=0 for i in range(n)):
        raise ValueError("zero diagonal required")
    adjacency=[[(j,w) for j,w in enumerate(row) if w>0] for row in graph]
    out=[]
    for start in range(n):
        row=[None]*n;row[start]=0
        pending=[(0,start)]
        while pending:
            d,i=heapq.heappop(pending)
            if row[i]!=d:continue
            for j,w in adjacency[i]:
                candidate=d+w
                if row[j] is None or candidate<row[j]:
                    row[j]=candidate;heapq.heappush(pending,(candidate,j))
        out.append(row)
    return out


def review(graph,observed):
    expected=distances(graph);n=len(expected)
    if not isinstance(observed,list) or len(observed)!=n or any(not isinstance(row,list) or len(row)!=n for row in observed):
        raise ValueError("square output of approved dimension required")
    if any(v is not None and (type(v) is not int or v<0) for row in observed for v in row):
        raise ValueError("integer distances or null required")
    diffs=[{"source":i,"target":j,"expected":wanted,"observed":got}
           for i,(a,b) in enumerate(zip(expected,observed)) for j,(wanted,got) in enumerate(zip(a,b)) if wanted!=got]
    return {"match":not diffs,"different_count":len(diffs),"differences":diffs}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--require-graph-sha256",required=True);a=p.parse_args()
    try:
        with a.approved.open("rb") as f: raw=f.read(4*1024*1024+1)
        if len(raw)>4*1024*1024 or hashlib.sha256(raw).hexdigest()!=a.require_graph_sha256:
            raise ValueError("approved graph pin")
        src=json.loads(raw)
        with a.observed.open("rb") as f: target=f.read(4*1024*1024+1)
        if len(target)>4*1024*1024:raise ValueError("output budget")
        report=review(src,json.loads(target))
    except (OSError,ValueError,TypeError):
        p.exit(2,"shortest path evidence unavailable\n")
    print(json.dumps(report,sort_keys=True));return int(not report["match"])


if __name__=="__main__":
    raise SystemExit(main())
