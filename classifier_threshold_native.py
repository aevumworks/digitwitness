"""Native ROC/DET thresholds, evaluated on original unrounded integer scores."""
import json
import numpy as np
import sklearn
from sklearn.metrics import roc_curve,det_curve
from classifier_threshold_receipt import review,expected_counts


def replay():
    results=[]
    for base in (10,2**53-1,2**53,2**53+2,1_700_000_000_000_000_000,-2**53-1):
        for reverse in (False,True):
            scores=[base,base+1,base,base+1];labels=[0,1,0,1]
            if reverse:scores.reverse();labels.reverse()
            plan={"scores":scores,"labels":labels}
            for name,curve in (("roc",roc_curve),("det",det_curve)):
                fpr,other,thresholds=curve(np.array(labels),np.array(scores,dtype=np.int64))
                rows=[]
                for fp,rate,threshold in zip(fpr,other,thresholds):
                    cut="+inf" if np.isposinf(threshold) else "-inf" if np.isneginf(threshold) else str(int(threshold))
                    row={"threshold":cut,"fp":round(float(fp)*2),
                         "tp":round((float(rate) if name=="roc" else 1-float(rate))*2)}
                    rows.append(row)
                receipt=review(plan,rows)
                # Explicit finite integer cuts and infinity, no float conversion.
                controls=[{"threshold":"+inf","fp":0,"tp":0},
                          {"threshold":str(base+1),"fp":0,"tp":2},
                          {"threshold":str(base),"fp":2,"tp":2}]
                assert review(plan,controls)["matched"]
                results.append({"base":str(base),"reverse":reverse,"curve":name,
                                "native_matches":receipt["matched"],"native_rows":rows,
                                "mismatches":receipt["issues"],"integer_controls_match":True})
    return {"sklearn":sklearn.__version__,"cases":results}


if __name__=="__main__":print(json.dumps(replay(),sort_keys=True))
