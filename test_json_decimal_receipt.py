import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import sys
from json_decimal_batch_replay import SOURCE
from json_decimal_receipt import compare


class DecimalReceiptTests(unittest.TestCase):
    def test_exact_numbers_reordered_and_equivalent_spellings(self):
        a='[{"k":"a","n":0.0000000010},{"k":"b","n":-0},{"k":"c","n":9007199254740993}]'
        b='[{"k":"c","n":9007199254740993},{"k":"a","n":1e-9},{"k":"b","n":0e1}]'
        self.assertTrue(compare(a,b,'k',['n'])['matched'])
        report=compare(a,'[{"k":"a","n":"0.0000000010"},{"k":"c"},{"k":"new","n":2}]','k',['n'])
        self.assertEqual(report['missing_reference_indices'],[1])
        self.assertEqual(report['added_delivery_indices'],[2])
        self.assertEqual([r['status'] for r in report['changes']],['non_numeric_type','missing_field'])
        self.assertEqual(compare(a,'[]','k',['n'])['missing_reference_indices'],[0,1,2])

    def test_ambiguous_or_unavailable_inputs(self):
        source='[{"k":"a","n":3}]'
        for bad in ('[{"k":"a","n":3,"n":4}]','[{"k":"a","n":NaN}]',
                    '[{"k":"a","n":3},{"k":"a","n":3}]','[{"k":"a","n":1e10001}]'):
            with self.assertRaises(ValueError):
                compare(source,bad,'k',['n'])
        with self.assertRaises(ValueError):
            compare('[{"k":"a","n":"3"}]',source,'k',['n'])

    @unittest.skipUnless(shutil.which('node'),'native Node runtime')
    def test_native_number_roundtrip(self):
        output=subprocess.check_output(['node','-e','process.stdout.write(JSON.stringify(JSON.parse(process.argv[1])))',SOURCE.decode()],text=True)
        result=compare(SOURCE.decode(),output,'key',['value'])
        self.assertEqual(result['reference_rows'],6)
        self.assertEqual(result['delivered_rows'],6)
        self.assertEqual([r['reference_index'] for r in result['changes']],[0,1,2,3])
        self.assertEqual([r['status'] for r in result['changes']],['different_value']*3+['non_numeric_type'])

    def test_cli_no_values_and_exit_codes(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); a=root/'a'; b=root/'b'
            a.write_text('[{"k":"private-id","n":9007199254740993}]',encoding='utf-8')
            for text,status in [(a.read_text(),0),('[{"k":"private-id","n":9007199254740992}]',1),('bad',2)]:
                b.write_text(text,encoding='utf-8')
                run=subprocess.run([sys.executable,'json_decimal_receipt.py',str(a),str(b),'--key','k','--field','n'],capture_output=True,text=True)
                self.assertEqual(run.returncode,status,run.stderr)
                self.assertNotIn('private-id',run.stdout+run.stderr)
                self.assertNotIn('9007199254740993',run.stdout+run.stderr)
                if status!=2:
                    self.assertEqual(json.loads(run.stdout)['matched'],status==0)
