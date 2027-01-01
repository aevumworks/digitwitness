"""Run the fixed-source single-column list delivery demo without installation."""
import argparse
import hashlib
import json
from pathlib import Path
from ragged_float_receipt import review

ROOT=Path(__file__).resolve().parent/'examples/ragged-float-demo'
MANIFEST_SHA='b641f73ffc6a11fff4f1ddfbc90e209358c6d2dca0e3ccfd4ecf9ea0a9927611'


def checked(path,expected):
    value=path.read_bytes()
    if hashlib.sha256(value).hexdigest()!=expected:raise ValueError(f'fixture digest mismatch: {path.name}')
    return value


def run(root=ROOT, native=False):
    root=Path(root)
    manifest=json.loads(checked(root/'manifest.json',MANIFEST_SHA))
    approved=json.loads(checked(root/'approved.json',manifest['approved_sha256']))
    results=[]
    for case in manifest['cases']:
        name=case['name'];path=root/f'{name}.parquet'
        checked(path,case['parquet_sha256'])
        captured=json.loads(checked(root/f'{name}.json',case['json_sha256']))
        if native:
            from ragged_float_parquet import capture
            actual,sha=capture(path)
            if sha!=case['parquet_sha256'] or not review(captured,actual)['ok']:
                raise ValueError(f'native capture mismatch: {name}')
        else:actual=captured
        results.append(dict(case=name,**review(approved,actual)))
    return dict(route='direct-parquet' if native else 'pinned-json-replay',results=results,
                matched=sum(r['ok'] for r in results),mismatched=sum(not r['ok'] for r in results))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--parquet',action='store_true');a=p.parse_args()
    try:r=run(native=a.parquet)
    except (OSError,ValueError,ImportError) as e:p.exit(2,f'{e}\n')
    print(json.dumps(r,sort_keys=True,indent=2));return int(r['mismatched']>0)

if __name__=='__main__':raise SystemExit(main())
