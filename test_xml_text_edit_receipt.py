import hashlib,unittest
from xml_text_edit_receipt import review,splice
class TestXMLTextEdit(unittest.TestCase):
    def test_xml_leaf_and_scope(self):
        src=b'<root><x a="1">ac</x><y>same</y></root>';pin=hashlib.sha256(src).hexdigest()
        def check(raw):return review(src,raw,pin,[0],"x",1,0,"b")["matched"]
        self.assertTrue(check(b'<root><x a="1">abc</x><y>same</y></root>'))
        self.assertFalse(check(src))
        self.assertFalse(check(b'<root><x a="2">abc</x><y>same</y></root>'))
        self.assertFalse(check(b'<root><x a="1">abc</x><y>different</y></root>'))
        self.assertFalse(check(b'<root><y>same</y><x a="1">abc</x></root>'))
        self.assertEqual(splice("A😀Z",2,0,"x"),"A😀xZ")
        self.assertEqual(splice("",0,0,"a"),"a")
        with self.assertRaises(ValueError):check(b'<!DOCTYPE root [<!ENTITY a "abc">]><root><x>&a;</x></root>')
        with self.assertRaises(ValueError):review(src,src,"0"*64,[0],"x",1,0,"b")
