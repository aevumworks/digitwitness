"""Exact bounded contiguous Arrow partitioning, including schema-preserving empty slices."""

def chunk_sizes(rows,n):
    if type(rows) is not int or rows<0 or type(n) is not int or not 1<=n<=4096:
        raise ValueError("nonnegative row count and bounded partition count")
    q,r=divmod(rows,n)
    return [q+int(i<r) for i in range(n)]

def partition(data,n):
    import pyarrow as pa
    if not isinstance(data,(pa.Table,pa.RecordBatch)):
        raise ValueError("Arrow Table or RecordBatch required")
    if type(n) is not int or not 1<=n<=4096:
        raise ValueError("explicit bounded partition count")
    start=0;parts=[]
    for count in chunk_sizes(data.num_rows,n):
        part=data.slice(start,count)
        if not part.schema.equals(data.schema,check_metadata=True) or part.num_rows!=count:
            raise ValueError("partition shape or schema disagreement")
        parts.append(part);start+=count
    if start!=data.num_rows:raise ValueError("partition coverage")
    return parts

def review(data,parts,n):
    """Read-only exact check of approved Arrow schema and contiguous underlying values."""
    import pyarrow as pa
    if not isinstance(data,(pa.Table,pa.RecordBatch)) or type(n) is not int or not 1<=n<=4096:
        raise ValueError("approved Arrow source and bounded n")
    if not isinstance(parts,(list,tuple)) or len(parts)>4096:
        raise ValueError("bounded observed partition list")
    schema=True;content=True;position=0;sizes=[]
    for part in parts:
        if not isinstance(part,(pa.Table,pa.RecordBatch)):raise ValueError("observed Arrow partitions")
        sizes.append(part.num_rows)
        schema=schema and part.schema.equals(data.schema,check_metadata=True)
        truth=data.slice(position,part.num_rows)
        if truth.num_rows!=part.num_rows or not part.schema.equals(truth.schema,check_metadata=True):
            content=False
        else:
            # Compare columns in order; names alone are not sufficient.
            for j in range(data.num_columns):
                a=part.column(j);b=truth.column(j)
                if isinstance(a,pa.ChunkedArray):a=a.combine_chunks()
                if isinstance(b,pa.ChunkedArray):b=b.combine_chunks()
                if not a.equals(b):content=False
        position+=part.num_rows
    return {"matched":len(parts)==n and schema and content and position==data.num_rows,
            "partition_count":len(parts),"requested_count":n,"sizes":sizes,"schema_matches":schema,
            "ordered_values_match":content and position==data.num_rows,"row_count_matches":position==data.num_rows}
