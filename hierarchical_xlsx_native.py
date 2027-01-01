"""Real end-to-end CSV parse, XLSX writer, independent workbook cell reader."""
import io,itertools,hashlib,json
import pandas as pd
import openpyxl
from hierarchical_csv_native import fixture
from hierarchical_csv_receipt import padded_csv,project
from hierarchical_xlsx_receipt import check,observed_excel


def run():
    counts={r:{'calls':0,'match':0,'wrong':0,'lost_nonempty_cells':0} for r in ('c','python','padded-c')}
    signature=hashlib.sha256()
    for depth,width,short,quoted in itertools.product((2,3),(2,5),(0,3),(False,True)):
        source=fixture(depth,width,short,1,quoted);expected=project(source,depth)
        for route in counts:
            df=pd.read_csv(io.BytesIO(padded_csv(source,depth) if route=='padded-c' else source),header=list(range(depth)),index_col=0,engine='c' if route=='padded-c' else route,dtype='string',keep_default_na=False,na_values=[''])
            out=io.BytesIO();df.to_excel(out,engine='openpyxl',merge_cells=True)
            raw=out.getvalue();result=check(source,depth,raw);observed=observed_excel(raw,depth,width)
            if result['accepted']!=(observed==expected):raise ValueError('independent worksheet check disagreed')
            stat=counts[route];stat['calls']+=1;stat['match' if result['accepted'] else 'wrong']+=1;stat['lost_nonempty_cells']+=result['lost_nonempty_cells'] or 0
            signature.update(json.dumps([depth,width,short,quoted,route,observed],sort_keys=True,separators=(',',':')).encode())
    return dict(pandas=pd.__version__,openpyxl=openpyxl.__version__,counts=counts,logical_sha256=signature.hexdigest())

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
