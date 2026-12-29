import hashlib,unittest
from offset_admission_receipt import admit,review
class OffsetAdmission(unittest.TestCase):
    def test_explicit_offset_and_source(self):
        a='2026-01-01T00:00:00+05:30';b='2026-01-01T00:00:00+0530';x=admit(a);y=admit(b)
        self.assertEqual(x['offset_minutes'],330);self.assertEqual(x['utc'],'2025-12-31T18:30:00+00:00')
        self.assertEqual(x['source_sha256'],hashlib.sha256(a.encode()).hexdigest());self.assertTrue(review(a,x)['matched']);self.assertFalse(review(a,y)['matched'])
        self.assertFalse(review(a,dict(x,offset_minutes=331))['matched']);self.assertFalse(review(a,dict(x,utc='2025-12-31T18:31:00+00:00'))['matched'])
        self.assertEqual(admit('2026-01-01T00:00:00.1Z')['utc'],'2026-01-01T00:00:00.100000+00:00')
    def test_refuses_normalized_out_of_profile(self):
        base='2026-01-01T00:00:00'
        for suffix in ('+05:75','+0575','-05:99','+24:00','-00:00','-0000','+05','Z\n','+٠٥:٣٠',''):
            with self.subTest(suffix=suffix),self.assertRaises(ValueError):admit(base+suffix)
        for bad in ('0','2026-02-30T00:00:00Z','2026-01-01T00:00:60Z','2026-01-01T00:00:00.1234567Z'):
            with self.assertRaises(ValueError):admit(bad)
