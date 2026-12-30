import csv
import hashlib
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from grouped_integer_table import export,review,policy
from grouped_integer_receipt import NULL

def encode(rows):
    f=io.StringIO(newline="");csv.writer(f,lineterminator="\r\n").writerows(rows);return f.getvalue().encode()

class Table(unittest.TestCase):
    def test_composite_tuple_exact_and_output_exclusive(self):
        keys=["zone","date"];amount="amount"
        source=encode([["unused","date","amount","zone"],["x","b|c",1,"a"],["y","c",2,"a|b"],
                       ["z","line\r\nbreak",NULL,""],["w","line\r\nbreak",3,NULL],
                       ["v","c",9223372036854775807,"a|b"]])
        pin=hashlib.sha256(source).hexdigest()
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"grouped.csv"
            info=export(source,pin,keys,amount,p)
            expected=encode([["zone","date","row_count","value_count","amount_sum"],
                ["","line\r\nbreak",1,0,NULL],[NULL,"line\r\nbreak",1,1,3],
                ["a","b|c",1,1,1],["a|b","c",2,2,9223372036854775809]])
            self.assertEqual(p.read_bytes(),expected)
            self.assertTrue(review(source,expected,pin,keys,amount,info["policy_sha256"])["matched"])
            with self.assertRaises(FileExistsError):export(source,pin,keys,amount,p)
            self.assertEqual(p.read_bytes(),expected)
            with self.assertRaises(ValueError):review(source,expected,pin,keys[::-1],amount,info["policy_sha256"])
            with self.assertRaises(ValueError):export(source,pin,keys,amount,Path(tmp)/"wrong.csv","0"*64)
            self.assertFalse((Path(tmp)/"wrong.csv").exists())
    def test_large_and_wrong_group(self):
        keys=["bucket","period"];amount="v";r=50;g=200
        source=encode([["bucket","period","v"]]+[[f"k{i%10}",f"{i//10}",str(j+10**20)] for i in range(g) for j in range(r)])
        pin=hashlib.sha256(source).hexdigest()
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"result.csv";export(source,pin,keys,amount,p)
            expected=r*10**20+r*(r-1)//2
            independent=encode([keys+["row_count","value_count","amount_sum"]]+[[f"k{i%10}",f"{i//10}",r,r,expected] for i in range(g)])
            result=review(source,independent,pin,keys,amount);self.assertTrue(result["matched"]);self.assertEqual(result["source_rows"],10000)
            bad=independent.replace(b"k0,0,",b"unknown,0,",1)
            result=review(source,bad,pin,keys,amount);self.assertFalse(result["matched"]);self.assertEqual(result["source_rows"],result["reported_rows"])
    def test_schema_boundary(self):
        for header in (["g","g","v"],["g","other"]):
            source=encode([header])
            with TemporaryDirectory() as tmp:
                p=Path(tmp)/"none.csv"
                with self.assertRaises(ValueError):export(source,hashlib.sha256(source).hexdigest(),["g"],"v",p)
                self.assertFalse(p.exists())
        with self.assertRaises(ValueError):policy(["row_count"],"v")

    def test_bounded_integer_cache_and_inplace_summary_match_oracle(self):
        from grouped_integer_table import source_table
        import random
        rng=random.Random(43)
        keys=["zone","period"]
        for n in (0,1,257,1000,20000):
            rows=[]
            wanted={}
            for i in range(n):
                key=(rng.choice(["é","e\u0301","A,B","","含\r\n行"]),str(i%257))
                v=rng.choice([None,0,1,-10**39+1,10**39-1,i])
                rows.append([*key,NULL if v is None else str(v)])
                g=wanted.setdefault(key,[])
                g.append(v)
            a=encode([keys+["v"],*rows])
            expected={k:(len(v),sum(x is not None for x in v),
                           sum(x for x in v if x is not None) if any(x is not None for x in v) else None)
                      for k,v in wanted.items()}
            actual,count=source_table(a,keys,"v")
            self.assertEqual(count,n)
            self.assertEqual(actual,expected)
            self.assertEqual(list(actual),list(expected))
            for bad in ("01","-0","1.5","9"*41):
                with self.assertRaises(ValueError):
                    source_table(a+encode([["late","x",bad]]),keys,"v")
