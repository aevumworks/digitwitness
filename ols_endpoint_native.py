"""Compare full-length ordinary Lars paths to an exact OLS endpoint."""
import json, random, warnings
import numpy as np
import sklearn
from sklearn.linear_model import Lars, LinearRegression
from ols_endpoint_receipt import review

def fixtures():
    for seed in range(64):
        rng=random.Random(seed+1200)
        yield f"random-{seed}",[[rng.randrange(-9,10) for _ in range(5)] for _ in range(20)],[rng.randrange(-20,21) for _ in range(20)]
    for seed in range(64):
        rng=random.Random(seed+3200)
        weights=[[rng.randrange(-5,6) for _ in range(3)] for _ in range(8)]
        x=[]
        for _ in range(24):
            latent=[rng.randrange(-8,9) for _ in range(3)]
            x.append([sum(a*b for a,b in zip(w,latent))+rng.randrange(-3,4) for w in weights])
        yield f"correlated-{seed}",x,[rng.randrange(-30,31) for _ in range(24)]
    for p in range(2,6):
        x=[[int(i==j) for j in range(p)] for i in range(p)]*2
        yield f"orthogonal-{p}",x,[3*(i%p)-4 for i in range(2*p)]

def replay():
    rows=[]
    for name,x,y in fixtures():
        X,Y=np.array(x,dtype=np.float64),np.array(y,dtype=np.float64)
        with warnings.catch_warnings(record=True) as w:
            fit=Lars(fit_intercept=False,n_nonzero_coefs=X.shape[1]).fit(X,Y)
        control=LinearRegression(fit_intercept=False).fit(X,Y)
        a=review(x,y,fit.coef_.tolist());b=review(x,y,control.coef_.tolist())
        rows.append({"fixture":name,"lars_match":a["matches"],"lars_wrong_columns":len(a["mismatches"]),"ols_match":b["matches"],"warnings":len(w)})
    return {"sklearn":sklearn.__version__,"rows":rows}
if __name__=="__main__": print(json.dumps(replay(),indent=2))
