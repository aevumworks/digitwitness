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
    def test_batch_record_alignment_and_independent_integer_oracle(self):
        import random
        import xarray as xr
        from ordered_cross_receipt import cross_batch_on_basis,expected
        rng=random.Random(7712);basis=['lon','lat','z'];records=[f'r{i:04d}' for i in range(512)]
        left={r:{'lat':rng.randint(-1000,1000),'lon':rng.randint(-1000,1000)} for r in records}
        right={r:{'z':rng.randint(-1000,1000),'lon':rng.randint(-1000,1000)} for r in records}
        a=xr.DataArray([[left[r][c] for r in records] for c in ['lat','lon']],dims=('component','record'),coords={'record':records,'component':['lat','lon']})
        reversed_records=records[::-1]
        b=xr.DataArray([[right[r][c] for c in ['z','lon']] for r in reversed_records],dims=('record','component'),coords={'record':reversed_records,'component':['z','lon']})
        oa,ob=a.copy(deep=True),b.copy(deep=True)
        result=cross_batch_on_basis(a,b,'record','component',basis,missing='zero')
        self.assertEqual(result.coords['record'].values.tolist(),records)
        self.assertEqual(result.coords['component'].values.tolist(),basis)
        target=[[expected({'basis':basis,'left':left[r],'right':right[r],'missing':'zero'})[c] for c in basis] for r in records]
        self.assertEqual(result.values.tolist(),target)
        # Compare the actual native batch to an independently pinned CSV
        # receipt using source rows in different orders.
        import csv,io,hashlib
        from ordered_cross_csv import approved,compare,table,export
        def csv_bytes(mapping,order,columns):
            buf=io.StringIO(newline='');w=csv.writer(buf,lineterminator='\r\n');w.writerow(['record',*columns])
            for k in order:w.writerow([k,*[mapping[k][c] for c in columns]])
            return buf.getvalue().encode()
        x=csv_bytes(left,records,['lat','lon']);y=csv_bytes(right,reversed_records,['z','lon'])
        plan={'basis':basis,'missing':'zero','left_sha256':hashlib.sha256(x).hexdigest(),'right_sha256':hashlib.sha256(y).hexdigest()}
        receipt_rows=approved(plan,x,y)
        actual={k:dict(zip(basis,row)) for k,row in zip(records,result.values.tolist())}
        self.assertTrue(compare(receipt_rows,actual)['accepted'])
        self.assertTrue(compare(receipt_rows,table(export(receipt_rows,basis),basis,True))['accepted'])

        with self.assertRaises(ValueError):cross_batch_on_basis(a,b.isel(record=slice(1,None)),'record','component',basis,missing='zero')
        duplicate=b.assign_coords(record=[records[0]]*len(records))
        with self.assertRaises(ValueError):cross_batch_on_basis(a,duplicate,'record','component',basis,missing='zero')
        xr.testing.assert_identical(a,oa);xr.testing.assert_identical(b,ob)
if __name__=='__main__':unittest.main()
