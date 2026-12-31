"""Independently verify zero-baseline stacked-area path support and heights."""
import math
def expected(layers):
    if not layers or not layers[0] or any(len(row)!=len(layers[0]) for row in layers):
        raise ValueError("nonempty rectangular layer roster")
    if any(v is not None and (type(v) is not int or v<0) for row in layers for v in row):
        raise ValueError("nonnegative integer or null source values")
    rows=[]
    for layer in range(len(layers)):
        runs=[];run=[]
        for i in range(len(layers[0])):
            prefix=[layers[k][i] for k in range(layer+1)]
            if None in prefix:
                if run:runs.append(run);run=[]
            else:
                bottom=sum(prefix[:-1]);top=bottom+prefix[-1]
                run.extend(sorted({(i,bottom),(i,top)}))
        if run:runs.append(run)
        rows.append(runs)
    return rows
def review(layers,observed):
    wanted=expected(layers)
    if len(observed)!=len(wanted):raise ValueError("layer count mismatch")
    got=[]
    for paths in observed:
        runs=[]
        for path in paths:
            if any(len(point)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) for v in point) for point in path):
                raise ValueError("invalid path vertices")
            runs.append(sorted({tuple(p) for p in path}))
        got.append(sorted(runs))
    affected=[i for i,(a,b) in enumerate(zip(wanted,got)) if a!=b]
    return {"accepted":not affected,"affected_layers":affected,
            "expected_path_counts":[len(v) for v in wanted],"observed_path_counts":[len(v) for v in got]}
