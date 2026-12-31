"""Round bounded Arrow decimal arrays exactly, retaining declared scale and chunk order."""
from decimal import Decimal
from decimal_round_receipt import expected,MAX_ROWS,coefficient as validate_coefficient


def unscaled(value,scale):
    if type(scale) is not int or not 0<=scale<=76:raise ValueError("bounded scale required")
    if value is None:return None
    if not isinstance(value,Decimal) or not value.is_finite():raise ValueError("finite Decimal required")
    sign,digits,exponent=value.as_tuple()
    if len(digits)>76 or abs(exponent)>76:raise ValueError("bounded decimal representation required")
    # Decimal.as_tuple() does not apply the ambient Decimal context.
    integer=0
    for digit in digits:integer=integer*10+digit
    shift=exponent+scale
    if shift>=0:
        integer*=10**shift
    else:
        integer,remainder=divmod(integer,10**(-shift))
        if remainder:raise ValueError("value differs from declared fixed scale")
    return str(-integer if sign and integer else integer)


def exact_decimal(coefficient,scale):
    if type(scale) is not int or not 0<=scale<=76:raise ValueError("bounded scale required")
    if coefficient is None:return None
    validate_coefficient(coefficient,76)
    negative=coefficient.startswith("-")
    digits=tuple(int(d) for d in coefficient.lstrip("-"))
    return Decimal((int(negative),digits,-scale))


def round_array(array,ndigits,mode):
    import pyarrow as pa
    if not isinstance(array,(pa.Array,pa.ChunkedArray)) or not (pa.types.is_decimal128(array.type) or pa.types.is_decimal256(array.type)):
        raise ValueError("Decimal128 or Decimal256 array required")
    if len(array)>MAX_ROWS:raise ValueError("bounded array required")
    typ=array.type
    p,s=typ.precision,typ.scale
    # Validate even an empty chunked array.
    expected({"precision":p,"scale":s,"ndigits":ndigits,"mode":mode,"coefficients":[]})
    def convert(chunk):
        coeff=[unscaled(v,s) for v in chunk.to_pylist()]
        rounded=expected({"precision":p,"scale":s,"ndigits":ndigits,"mode":mode,"coefficients":coeff})
        return pa.array([exact_decimal(v,s) for v in rounded],type=typ)
    if isinstance(array,pa.ChunkedArray):
        return pa.chunked_array([convert(chunk) for chunk in array.chunks],type=typ)
    return convert(array)
