import unittest
from onnx import TensorProto,numpy_helper
from onnx_inline_string_tensor import object_feed,decode_inline_strings


class NativeInlineTests(unittest.TestCase):
    def test_object_and_raw_preserve_exact_text(self):
        for plan in ({"shape":[2,2],"values":["\x00lead","trail\x00","中😀",""]},
                     {"shape":[],"values":["\x00"]},{"shape":[0,2],"values":[]}):
            arr=object_feed(plan)
            self.assertEqual(list(arr.shape),plan["shape"])
            self.assertEqual(arr.ravel(order="C").tolist(),plan["values"])
            tensor=numpy_helper.from_array(arr,"fixture")
            self.assertEqual(decode_inline_strings(tensor),plan)
    def test_refuse_unsupported_storage_and_invalid_utf8(self):
        self.assertRaises(ValueError,object_feed,{"shape":[1],"values":[1]})
        for raw,location,dims in (([b"bad\xff"],TensorProto.DEFAULT,[1]),
                                  ([b"valid"],TensorProto.EXTERNAL,[1]),
                                  ([b"valid"],TensorProto.DEFAULT,[2])):
            t=TensorProto(data_type=TensorProto.STRING,dims=dims,string_data=raw,data_location=location)
            with self.assertRaises(ValueError):decode_inline_strings(t)

if __name__=="__main__":unittest.main()
