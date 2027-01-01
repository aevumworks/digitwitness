import json
import pytest
from absolute_tolerance_receipt import review


def study():
    plan=[];observed=[]
    for exponent in (52,53,54,60):
        for sign in (-1,1):
            base=sign*2**exponent
            for typ in (int,float):
                for delta in range(-4,5):
                    for tol in range(5):
                        id=f'{exponent}/{sign}/{typ.__name__}/{delta}/{tol}'
                        expected=typ(base);actual=base+delta
                        plan.append(dict(id=id,expected=expected,actual=actual,absolute=tol))
                        observed.append(dict(id=id,accepted=bool(actual==pytest.approx(expected,abs=tol,rel=0))))
    r=review(plan,observed)
    return dict(pytest=pytest.__version__,summary=r,rows=[[p['id'],o['accepted']] for p,o in zip(plan,observed)])

if __name__=='__main__':print(json.dumps(study(),sort_keys=True,separators=(',',':')))
