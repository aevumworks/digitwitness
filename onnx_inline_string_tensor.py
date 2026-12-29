"""Prepare exact object-string feeds and decode inline ONNX string bytes."""
from string_tensor_receipt import _tensor,review,MAX_VALUES,MAX_BYTES


def object_feed(expected):
    """Build from independently approved literal values, not a lossy array."""
    import numpy as np
    shape,values=_tensor(expected,expected=True)
    output=np.empty(shape,dtype=object)
    output.flat[:]=values
    observed={"shape":list(output.shape),"values":output.ravel(order="C").tolist()}
    if not review(expected,observed)["matched"]:raise ValueError("object feed does not preserve approved literals")
    return output


def decode_inline_strings(tensor):
    """Decode only inline UTF-8 string_data; no external data or model execution."""
    from onnx import TensorProto
    if not isinstance(tensor,TensorProto) or tensor.data_type!=TensorProto.STRING:
        raise ValueError("inline ONNX string tensor required")
    if (tensor.HasField("segment") or tensor.data_location==TensorProto.EXTERNAL or tensor.external_data or tensor.raw_data or
        tensor.float_data or tensor.int32_data or tensor.int64_data or tensor.double_data or tensor.uint64_data or
        len(tensor.string_data)>MAX_VALUES):
        raise ValueError("unsupported tensor storage")
    values=[];total=0
    for raw in tensor.string_data:
        total+=len(raw)
        if total>MAX_BYTES:raise ValueError("string bytes exceed budget")
        values.append(raw.decode("utf-8"))
    result={"shape":list(tensor.dims),"values":values}
    _tensor(result,expected=True)
    return result
