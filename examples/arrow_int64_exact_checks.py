"""Native checks of the public buffer adapter; no optional skips."""
import numpy as np
import pandas as pd
import pyarrow as pa
from arrow_int64_exact import exact_integer_array, MAX_ROWS


def main():
    checked=0
    for offset in range(16):
        for length in range(18):
            values=[None if i%3==1 else (-1)**i*(2**53+i) for i in range(offset+length+1)]
            parent=pa.array(values,type=pa.int64())
            a=parent.slice(offset,length)
            for i in range(length+1):
                c=pa.chunked_array([a.slice(0,i),pa.array([],type=pa.int64()),a.slice(i)],type=pa.int64())
                result=exact_integer_array(c)
                assert str(result.dtype)=="Int64"
                assert [None if pd.isna(x) else int(x) for x in result]==values[offset:offset+length]
                checked+=1
    storage=np.array([2**53+1,-2**53-3],dtype=np.int64)
    array=pa.array(storage,type=pa.int64())
    result=exact_integer_array(array)
    result[0]=7
    assert storage[0]==2**53+1
    storage[1]=3
    assert result[1]==-2**53-3
    for wrong in (pa.array([1.0]),pa.array([1],type=pa.uint64()),[1]):
        try:exact_integer_array(wrong)
        except TypeError:pass
        else:raise AssertionError("unsupported type accepted")
    try:exact_integer_array(pa.nulls(MAX_ROWS+1,type=pa.int64()))
    except ValueError:pass
    else:raise AssertionError("budget not enforced")
    print(f"{checked} exact offset/chunk checks; copy isolation and refusal controls passed")


if __name__=="__main__":
    main()
