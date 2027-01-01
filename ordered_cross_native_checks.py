import unittest
from ordered_cross_receipt import cross_on_basis
class NativeChecks(unittest.TestCase):
    def test_reordered_and_partial_inputs(self):
        import xarray as xr
        basis=['lon','lat','z'];a=xr.DataArray([2,1],dims='c',coords={'c':['lat','lon']});b=xr.DataArray([6,4],dims='c',coords={'c':['z','lon']})
        orig_a,orig_b=a.copy(deep=True),b.copy(deep=True)
        v=cross_on_basis(a,b,'c',basis,missing='zero')
        self.assertEqual(v.coords['c'].values.tolist(),basis);self.assertEqual(v.values.tolist(),[12,-6,-8])
        xr.testing.assert_identical(a,orig_a);xr.testing.assert_identical(b,orig_b)
    def test_explicit_policy_and_reject_invalid_labels(self):
        import xarray as xr
        a=xr.DataArray([1,2],dims='c',coords={'c':['lon','lat']});b=xr.DataArray([4,5,6],dims='c',coords={'c':['lon','lat','z']});basis=['lon','lat','z']
        for bad in (xr.DataArray([1,2],dims='c',coords={'c':['lon','lon']}),xr.DataArray([1,2],dims='c'),xr.DataArray([1.,2.],dims='c',coords={'c':['lon','lat']}),xr.DataArray([1,2],dims='c',coords={'c':['lon','w']}),xr.DataArray([1,10**12],dims='c',coords={'c':['lon','lat']})):
            with self.assertRaises(ValueError):cross_on_basis(bad,b,'c',basis,missing='zero')
        with self.assertRaises(ValueError):cross_on_basis(a,b,'c',basis,missing='unknown')
if __name__=='__main__':unittest.main()
