"""Explicit native pandas replay; not part of dependency-free discovery."""
import unittest
from test_categorical_roster_receipt import verify

class NativeRoster(unittest.TestCase):
 def test_native_matrix(self):
  from categorical_roster_replay import run,oracle,fixtures
  n=0
  for domains,rows in fixtures():
   expect=oracle(domains,rows)
   for mode in ('default','observed','full','explicit_roster'):
    got=run(domains,rows,mode);r=verify(domains,rows,got);self.assertEqual(r['matched'],got==expect)
    if mode=='explicit_roster':self.assertTrue(r['matched'])
    n+=1
  self.assertEqual(n,24)

if __name__=='__main__':unittest.main()
