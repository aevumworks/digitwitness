"""Exercise exact array output, nulls, chunks and ambient precision independently."""
from decimal import Decimal,localcontext
import pyarrow as pa
from decimal_round_array import round_array,unscaled

def verify():
    count=0
    for make,p,s in ((pa.decimal128,38,36),(pa.decimal256,76,74)):
        typ=make(p,s)
        with localcontext() as c:
            c.prec=110
            src=[Decimal("-"+"9"*2+"."+"9"*s),Decimal("1.125"),None,Decimal("-1.135"),Decimal("0.0001")]
            # towards_zero avoids rounding outside the declared precision near -100.
            oracle=[str(int(x.quantize(Decimal("0.01"),rounding="ROUND_DOWN").scaleb(s))) if x is not None else None for x in src]
            arr=pa.array(src,type=typ)
            chunked=pa.chunked_array([arr.slice(0,2),arr.slice(2,0),arr.slice(2)],type=typ)
        original=arr.to_pylist()
        for prec in (1,4,28,110):
            with localcontext() as c:
                c.prec=prec
                for a in (arr,chunked):
                    out=round_array(a,2,"towards_zero")
                    assert out.type==typ and [unscaled(x,s) for x in out.to_pylist()]==oracle
                    if isinstance(a,pa.ChunkedArray):
                        assert [len(x) for x in a.chunks]==[len(x) for x in out.chunks]
                    count+=1
        assert arr.to_pylist()==original
    for invalid,args in ((pa.array([1]),(0,"up")),
                         (pa.array([Decimal("9.99")],type=pa.decimal128(3,2)),(0,"up"))):
        try:round_array(invalid,*args)
        except ValueError:pass
        else:raise AssertionError("unsupported input or overflow was not refused")
    empty=pa.chunked_array([],type=pa.decimal128(7,2))
    assert round_array(empty,1,"half_to_even").type==empty.type
    try:round_array(empty,1,"invalid")
    except ValueError:pass
    else:raise AssertionError("empty input skipped policy validation")
    return count

if __name__=="__main__":print("actual array/chunked/context checks",verify())
