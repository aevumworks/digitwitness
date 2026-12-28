import csv
import hashlib
import io
import unittest
from grouped_integer_receipt import review,NULL

def csv_bytes(header,rows):
    f=io.StringIO(newline="");w=csv.writer(f,lineterminator="\n");w.writerow(header);w.writerows(rows)
    return f.getvalue().encode()

SOURCE=["group","amount"]
SUMMARY=["group","row_count","value_count","amount_sum"]
class GroupReceipt(unittest.TestCase):
    def test_exact_and_same_global_totals_drift(self):
        source=csv_bytes(SOURCE,[("A","1"),("A","2"),("B","7"),(NULL,NULL),("",0)])
        pin=hashlib.sha256(source).hexdigest()
        good=[("A",2,2,3),("B",1,1,7),(NULL,1,0,NULL),("",1,1,0)]
        self.assertTrue(review(source,csv_bytes(SUMMARY,reversed(good)),pin)["matched"])
        bad=[("A",1,1,7),("B",2,2,3),(NULL,1,0,0),("",1,1,0)]
        result=review(source,csv_bytes(SUMMARY,bad),pin)
        self.assertEqual(result["source_rows"],result["reported_rows"])
        self.assertFalse(result["matched"]);self.assertEqual(len(result["different_groups"]),3)
        self.assertFalse(review(source,csv_bytes(SUMMARY,good[:-1]),pin)["matched"])
        with self.assertRaises(ValueError):review(source,csv_bytes(SUMMARY,good+[good[0]]),pin)
        with self.assertRaises(ValueError):review(source,csv_bytes(SUMMARY,good),"0"*64)
    def test_large_exact_group_aggregation(self):
        # Closed-form independent expected count and sum; 100 groups,
        # 100 rows per group, each total crosses int64.
        width=100;repeat=100;amount=9223372036854775807
        source=csv_bytes(SOURCE,[(f"G{i:03d}",amount+j) for j in range(repeat) for i in range(width)])
        expected=repeat*amount+repeat*(repeat-1)//2
        summary=csv_bytes(SUMMARY,[(f"G{i:03d}",repeat,repeat,expected) for i in range(width)])
        result=review(source,summary,hashlib.sha256(source).hexdigest())
        self.assertTrue(result["matched"]);self.assertEqual(result["source_rows"],10000)
    def test_malformed_value_and_extra_group(self):
        for value in ("-0","00","+2","1e3",""):
            source=csv_bytes(SOURCE,[("A",value)])
            with self.assertRaises(ValueError):review(source,csv_bytes(SUMMARY,[("A",1,1,0)]),hashlib.sha256(source).hexdigest())
        source=csv_bytes(SOURCE,[("A",NULL)])
        self.assertEqual(review(source,csv_bytes(SUMMARY,[("A",1,0,NULL),("B",1,1,1)]),hashlib.sha256(source).hexdigest())["unexpected_groups"],1)
if __name__=="__main__":unittest.main()
