"""Eight native Parquet round-trips with unchanged decoded row values."""
import argparse,hashlib,json,tempfile
from pathlib import Path
from dictionary_domain_receipt import review,decode

def capture(a):
    import pyarrow as pa
    if pa.types.is_dictionary(a.type):
        return {"domain":a.dictionary.to_pylist(),"ordered":a.type.ordered,"values":a.to_pylist()}
    return {"domain":None,"ordered":None,"values":a.to_pylist()}

def raw(d):return json.dumps(d,sort_keys=True,separators=(",",":")).encode()

def run():
    import pyarrow as pa,pyarrow.parquet as pq,pandas as pd
    cases=[]
    with tempfile.TemporaryDirectory(prefix="dictionary-domain-") as td:
        path=Path(td)/"roundtrip.parquet"
        for ordered in (False,True):
            a=pa.DictionaryArray.from_arrays(pa.array([0,2,None,0,1],type=pa.int8()),pa.array(["medium","low","high","unused"]),ordered=ordered)
            expected=raw(capture(a))
            pin=hashlib.sha256(expected).hexdigest()
            source_sort=list(map(int,a.to_pandas().sort_values(kind="stable").index))
            for store_schema in (True,False):
                for use_dictionary in (True,False):
                    pq.write_table(pa.table({"grade":a}),path,store_schema=store_schema,use_dictionary=use_dictionary)
                    b=pq.read_table(path).column("grade").chunk(0)
                    got=capture(b)
                    if capture_file(path,"grade")!=got:raise ValueError("native capture disagrees")
                    r=review(expected,raw(got),pin)
                    actual_sort=list(map(int,b.to_pandas().sort_values(kind="stable").index))
                    cases.append({"ordered":ordered,"store_schema":store_schema,"use_dictionary":use_dictionary,
                                  "observed_domain":got["domain"],"observed_ordered":got["ordered"],
                                  "decoded_rows_match":r["decoded_rows_match"],"matched":r["matched"],
                                  "source_sort":source_sort,"observed_sort":actual_sort})
    return {"pyarrow":pa.__version__,"pandas":pd.__version__,"cases":cases}
def capture_file(path,column):
    import pyarrow.parquet as pq
    if not path.is_file() or not 0<path.stat().st_size<=16*1024*1024:
        raise ValueError("trusted small Parquet required")
    pf=pq.ParquetFile(path)
    if pf.metadata.num_rows>100000 or pf.schema_arrow.names.count(column)!=1:
        raise ValueError("explicit bounded column required")
    table=pf.read(columns=[column])
    a=table.column(0)
    if a.num_chunks!=1:raise ValueError("requires a single Arrow chunk")
    data=capture(a.chunk(0));decode(raw(data));return data

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--capture",type=Path);p.add_argument("--column")
    args=p.parse_args()
    if bool(args.capture)!=bool(args.column):p.error("capture and column must be supplied together")
    if args.capture:
        try:r=capture_file(args.capture,args.column)
        except (OSError,ValueError,TypeError):p.exit(2,"category capture unavailable\n")
    else:r=run()
    print(json.dumps(r,indent=2,sort_keys=True))

if __name__=="__main__":main()
