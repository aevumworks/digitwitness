"""Independent file replay of the exact distributed demo inputs."""
import polars as pl
from polars.testing import assert_frame_equal
from try_ragged_float import ROOT,run

if __name__=='__main__':
    direct=run(native=True);replayed=run()
    assert direct['results']==replayed['results']
    assert direct['matched']==1 and direct['mismatched']==5
    a=pl.read_parquet(ROOT/'exact.parquet');b=pl.read_parquet(ROOT/'repeated-sample.parquet')
    assert_frame_equal(a,b,check_row_order=True,check_exact=True)
    assert not direct['results'][1]['ok']
    print(f'{pl.__version__}: six real-file comparisons agree; native persisted list false acceptance confirmed')
