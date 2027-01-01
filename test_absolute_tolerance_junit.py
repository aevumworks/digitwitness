import pathlib,unittest,xml.etree.ElementTree as E
from absolute_tolerance_receipt import read
from absolute_tolerance_junit import reconcile
ROOT=pathlib.Path(__file__).resolve().parent
PLAN=read(ROOT/'examples/absolute-tolerance/plan.json','7508dcd5600856a77a2172a2cf6bdc479091b21f6d698ceea123aba05dc55e1f')


def fixture(states):
    suite=E.Element('testsuite');
    for row,state in zip(PLAN,states):
        c=E.SubElement(suite,'testcase',classname='test_measurements',name=f'test_measurement[{row["id"]}]')
        if state:E.SubElement(c,state)
    return E.tostring(suite)


class TestJUnit(unittest.TestCase):
    def test_same_counts_wrong_identity(self):
        r=reconcile(PLAN,fixture([None,'failure',None]),'test_measurements','test_measurement')
        self.assertEqual((r['expected_passes'],r['actual_passes']),(2,2));self.assertEqual((r['false_accepts'],r['false_rejects']),(1,1))
    def test_exact(self):
        r=reconcile(PLAN,fixture(['failure',None,None]),'test_measurements','test_measurement');self.assertTrue(r['matched'])
    def test_unavailable(self):
        for raw in (fixture([None,'skipped',None]),fixture([None,'error',None]),fixture([None]),b'<!DOCTYPE testsuite><testsuite/>'):
            with self.subTest(raw=raw),self.assertRaises(ValueError):reconcile(PLAN,raw,'test_measurements','test_measurement')
    def test_duplicate(self):
        root=E.fromstring(fixture([None,None,None]));root.append(root[0])
        with self.assertRaises(ValueError):reconcile(PLAN,E.tostring(root),'test_measurements','test_measurement')
