"""Reproduce short first-row loss with explicit literal hierarchy semantics."""
import csv,hashlib,io,itertools,json,warnings
import pandas as pd
from hierarchical_csv_receipt import project,padded_csv,review


def fixture(depth,width,short_at,missing,quoted):
    out=io.StringIO(newline='');writer=csv.writer(out,lineterminator='\n')
    for h in range(depth):writer.writerow(['id' if h==0 else '',*[f'level-{h}-{i}' for i in range(width)]])
    for i in range(4):
        values=[f'{i+1:02d}{j+1:02d}' for j in range(width)]
        if quoted:values[0]=['NA','a,b','line\nbreak','007'][i]
        writer.writerow([f'row-{i}',*(values[:width-missing] if i==short_at else values)])
    return out.getvalue().encode()


def observed(raw,depth,engine):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        df=pd.read_csv(io.BytesIO(raw),header=list(range(depth)),index_col=0,engine=engine,dtype='string',keep_default_na=False,na_values=[''])
    cols=[list(c) if isinstance(c,tuple) else [c] for c in df.columns]
    rows=[{'id':str(id),'values':[None if pd.isna(v) else str(v) for v in vals]} for id,vals in zip(df.index,df.itertuples(index=False,name=None))]
    return {'columns':cols,'rows':rows}, [type(w.message).__name__ for w in caught]


def run():
    counts={e:{'calls':0,'match':0,'wrong':0,'error':0,'lost_nonempty_cells':0,'wrong_without_warning':0} for e in ('c','python','padded-c')};samples=[]
    digest=hashlib.sha256()
    for depth,width,short_at,missing,quoted in itertools.product((2,3),(2,3,5),(0,1,3),(1,2),(False,True)):
        if missing>=width:continue
        raw=fixture(depth,width,short_at,missing,quoted);expected=project(raw,depth)
        for route in counts:
            stat=counts[route];stat['calls']+=1
            try: result,warn=observed(padded_csv(raw,depth) if route=='padded-c' else raw,depth,'c' if route=='padded-c' else route)
            except Exception as exc:stat['error']+=1;digest.update(type(exc).__name__.encode());continue
            ok=result==expected
            receipt=review(raw,depth,result)
            if receipt['accepted']!=ok:raise ValueError('independent receipt disagreed')
            stat['match' if ok else 'wrong']+=1
            if not ok:
                if not warn:stat['wrong_without_warning']+=1
                if result['columns']==expected['columns'] and [r['id'] for r in result['rows']]==[r['id'] for r in expected['rows']]:
                    stat['lost_nonempty_cells']+=sum(a is not None and b is None for x,y in zip(expected['rows'],result['rows']) for a,b in zip(x['values'],y['values']))
                if len(samples)<3:samples.append({'route':route,'source':raw.decode(),'expected':expected,'observed':result,'warnings':warn})
            digest.update(json.dumps([depth,width,short_at,missing,quoted,route,result,warn],sort_keys=True,separators=(',',':')).encode())
    return {'pandas':pd.__version__,'counts':counts,'examples':samples,'observations_sha256':digest.hexdigest()}

if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
