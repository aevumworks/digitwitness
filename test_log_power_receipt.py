import hashlib,json,math,subprocess,sys,tempfile,unittest
from pathlib import Path
from log_power_receipt import reference,review
class PowerBounds(unittest.TestCase):
    def test_exact_and_adjacent_binary64_values(self):
        for base,power in ((10,1000.),(3,243.),(2,1024.)):
            for x,lo,hi in ((math.nextafter(power,0),int(power)//base,int(power)),(power,int(power),int(power)),(math.nextafter(power,math.inf),int(power),int(power)*base)):
                r=reference({'base':base,'x_hex':x.hex()});self.assertEqual((r['lower'],r['upper']),(lo,hi))
                self.assertTrue(lo<=x<=hi)
    def test_wrong_bound_and_scope(self):
        r=review({'base':10,'x_hex':(1000.).hex()},{'lower_hex':(100.).hex(),'upper_hex':(1000.).hex()})
        self.assertFalse(r['matched']);self.assertFalse(r['lower_matches']);self.assertTrue(r['upper_matches'])
        with self.assertRaises(ValueError):reference({'base':True,'x_hex':(1.).hex()})
        with self.assertRaises(ValueError):reference({'base':10,'x_hex':(0.9).hex()})
        with self.assertRaises(ValueError):reference({'base':10,'x_hex':'nan'})
    def test_cli_pin_and_inputs_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'plan.json';a=Path(d)/'actual.json';p.write_text(json.dumps({'base':10,'x_hex':(1000.).hex()}));pin=hashlib.sha256(p.read_bytes()).hexdigest()
            for lo,h,code in ((1000.,pin,0),(100.,pin,1),(1000.,'0'*64,2)):
                a.write_text(json.dumps({'lower_hex':lo.hex(),'upper_hex':(1000.).hex()}));before=(p.read_bytes(),a.read_bytes());r=subprocess.run([sys.executable,'-S','-B','log_power_receipt.py',str(p),str(a),'--plan-sha256',h],capture_output=True);self.assertEqual(r.returncode,code,r.stderr);self.assertEqual(before,(p.read_bytes(),a.read_bytes()))
