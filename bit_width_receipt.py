"""Explicit fixed-width integer bitstring review, no implicit sign policy."""
import argparse
import json

def encode(value,width,mode):
    if type(value) is not int or type(width) is not int or not 1<=width<=4096:
        raise ValueError("positive bounded integer width required")
    if mode=='unsigned' or mode=='numpy_mixed' and value>=0:
        lo,hi=0,(1<<width)-1
    elif mode in ('signed','numpy_mixed'):
        lo,hi=-(1<<(width-1)),(1<<(width-1))-1
    else:raise ValueError("explicit representation required")
    if not lo<=value<=hi:raise ValueError("value does not fit declared width")
    return format(value & ((1<<width)-1),f'0{width}b')

def review(value,width,mode,observed):
    try:want=encode(value,width,mode)
    except ValueError:
        return {"status":"invalid_width_or_value","matches":False}
    if type(observed) is not str or len(observed)!=width or any(c not in '01' for c in observed):
        return {"status":"invalid_bitstring_shape","matches":False}
    return {"status":"match" if observed==want else "wrong_bits","matches":observed==want}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--value',type=int,required=True);p.add_argument('--width',type=int,required=True);p.add_argument('--mode',choices=['signed','unsigned','numpy_mixed'],required=True);p.add_argument('--observed');a=p.parse_args()
    if a.observed is None:
        try:print(encode(a.value,a.width,a.mode));return 0
        except ValueError as e:p.error(str(e))
    r=review(a.value,a.width,a.mode,a.observed);print(json.dumps(r));return 0 if r['matches'] else 1
if __name__=='__main__':raise SystemExit(main())
