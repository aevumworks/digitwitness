import copy
import json
from pathlib import Path
import unittest

from geoparquet_crs_receipt import metadata
from geoparquet_crs_native import CRS84


class GeoMetadataTests(unittest.TestCase):
    def test_declaration_states(self):
        g = {"encoding":"WKB","geometry_types":["Point"]}
        doc = {"version":"1.1.0","primary_column":"a","columns":{"a":g}}
        encode=lambda: metadata(json.dumps(doc).encode())["columns"]["a"]
        self.assertEqual(encode()["crs_state"],"default_crs84")
        g["crs"]=None
        self.assertEqual(encode()["crs_state"],"undefined")
        g["crs"]=CRS84
        self.assertEqual(encode()["crs_state"],"explicit")
        self.assertEqual(encode()["crs"],CRS84)
        self.assertIsNone(metadata(None))

    def test_invalid(self):
        for payload in (b'{"version":"1.0.0"}',b'{"version":"1.1.0","version":"1.1.0"}',
                        b'{"version":"1.1.0","primary_column":"a","columns":{"a":{"encoding":"WKB","crs":false}}}',
                        b'{"version":"1.1.0","primary_column":"a","columns":{"a":{"encoding":"point"}}}',
                        b'{"version":"1.1.0","primary_column":"a","columns":{"a":{"encoding":"WKB","crs":{"num":1e999}}}}'):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                metadata(payload)

    def test_multiple_binding(self):
        doc={"version":"1.1.0","primary_column":"x","columns":{
            "x":{"encoding":"WKB","crs":CRS84},"y":{"encoding":"WKB","crs":None}}}
        a=metadata(json.dumps(doc).encode())
        self.assertEqual(a["primary_column"],"x")
        self.assertEqual(a["columns"]["y"]["crs_state"],"undefined")
        b=copy.deepcopy(doc);b["primary_column"]="y"
        self.assertNotEqual(a,metadata(json.dumps(b).encode()))
        b=copy.deepcopy(doc);b["columns"]["x"]["crs"]=None
        self.assertNotEqual(a,metadata(json.dumps(b).encode()))

    def test_native_capture(self):
        r=json.loads(Path(__file__).with_name("geoparquet-crs-observed.json").read_text())
        self.assertEqual(len(r["cases"]),36)
        self.assertEqual(r["cli"],[{"method":m,"exit":i,"unchanged":True} for i,m in enumerate(("unchanged","missing_metadata","bad_pin"))])
        for c in r["cases"]:
            method=c["method"]
            self.assertEqual(c["geometry_bytes_match"],method!="reverse_rows")
            expected=method in ("arrow","pandas_schema","reverse_rows") or (
                method=="remove_crs" and c["crs"]=="missing") or (
                method=="set_null" and c["crs"]=="undefined")
            self.assertEqual(c["metadata_matches"],expected)
            self.assertEqual(c["matched"],expected and method!="reverse_rows")
