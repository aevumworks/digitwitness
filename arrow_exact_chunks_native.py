"""Native PyArrow single-chunk data-frame interchange vs exact explicit slicing."""
from collections import Counter
import itertools,json
import pyarrow as pa
from arrow_exact_chunks import partition,review

def table(rows,cols,kind):
    fields=[pa.field("id",pa.int64(),nullable=False),pa.field("label",pa.string()),pa.field("keep",pa.bool_())][:cols]
    schema=pa.schema(fields,metadata={b"fixture":b"chunk-plan"})
    arrays=[pa.array(list(range(rows)),type=fields[0].type)]
    if cols>1:arrays.append(pa.array([None if i%3==0 else f"R{i}" for i in range(rows)],type=fields[1].type))
    if cols>2:arrays.append(pa.array([None if i%3==0 else bool(i%2) for i in range(rows)],type=fields[2].type))
    b=pa.record_batch(arrays,schema=schema)
    return b if kind=="batch" else pa.Table.from_batches([b])

def run():
    counts=Counter();observed=[]
    for rows,cols,n,kind in itertools.product((1,2,4,5,7),(1,2,3),range(1,9),("table","batch")):
        data=table(rows,cols,kind)
        try:
            # _df is inspected solely for typed underlying data in the local experiment.
            # This is not a guarantee of public protocol-level metadata.
            chunks=list(data.__dataframe__().get_chunks(n))
            native=review(data,[x._df for x in chunks],n)
            status="match" if native["matched"] else "different"
        except (ValueError,TypeError,ZeroDivisionError) as e:
            status="unavailable";native={"error":type(e).__name__}
        control=review(data,partition(data,n),n)
        if not control["matched"]:raise ValueError("explicit partition differs")
        counts[(kind,status)]+=1
        observed.append([rows,cols,n,kind,status,native.get("error"),native.get("sizes"),native.get("schema_matches"),native.get("ordered_values_match"),native.get("row_count_matches"),control["sizes"]])
    return {"pyarrow":pa.__version__,"counts":[[k,s,v] for (k,s),v in sorted(counts.items())],"cases":len(observed),"columns":["rows","cols","requested","kind","status","native_error","native_sizes","native_schema","native_ordered_values","native_row_count","control_sizes"],"rows":observed}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":")))
