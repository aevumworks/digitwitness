"""Independent identity-preserving projection for flat nullable int64 structs."""
def rows_from_columns(names,columns,validity):
    if type(names) not in (tuple,list) or not 1<=len(names)<=256 or any(type(n) is not str for n in names) or len(set(names))!=len(names):
        raise ValueError("unique exact Unicode field names required")
    if any(len(n.encode("utf-8"))>4096 for n in names):raise ValueError("name byte budget")
    if type(validity) not in (list,tuple) or not 1<=len(validity)<=100000 or any(type(v) is not bool for v in validity):
        raise ValueError("explicit parent validity required")
    if type(columns) not in (tuple,list) or len(columns)!=len(names) or len(names)*len(validity)>1000000:
        raise ValueError("bounded positional column roster required")
    for col in columns:
        if type(col) not in (tuple,list) or len(col)!=len(validity) or any(v is not None and (type(v) is not int or not -2**63<=v<2**63) for v in col):
            raise ValueError("nullable signed int64 column required")
    return [dict(zip(names,(c[i] for c in columns))) if valid else None for i,valid in enumerate(validity)]

def exact_row(expected,actual):
    if expected is None:return actual is None
    if type(actual) is not dict or actual.keys()!=expected.keys():return False
    return all(type(actual[k]) is type(v) and actual[k]==v for k,v in expected.items())

def assess(expected,actual):
    if type(actual) not in (tuple,list) or len(expected)!=len(actual):raise ValueError("row roster mismatch")
    differences=[]
    for i,(a,b) in enumerate(zip(expected,actual)):
        if not exact_row(a,b):
            if type(a) is dict and type(b) is dict and a.keys()!=b.keys():kind="field_identity"
            elif type(a) is dict and type(b) is dict and all(a[k]==b[k] for k in a):kind="type_only"
            else:kind="row_or_value"
            differences.append({"row":i,"kind":kind})
    return {"matches":not differences,"rows":len(expected),"differences":differences}

def from_arrow(array):
    import pyarrow as pa
    if not isinstance(array,pa.StructArray) or not all(pa.types.is_int64(f.type) for f in array.type):
        raise ValueError("flat int64 StructArray only")
    names=[f.name for f in array.type]
    if not 1<=len(names)<=256 or len(set(names))!=len(names) or any(len(n.encode("utf-8"))>4096 for n in names):
        raise ValueError("invalid field roster")
    if not 1<=len(array)<=100000 or len(array)*len(names)>1000000:
        raise ValueError("row budget")
    return rows_from_columns(names,[array.field(i).to_pylist() for i in range(len(names))],array.is_valid().to_pylist())
