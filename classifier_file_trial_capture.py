"""Capture fictional CSV files from actual sklearn ROC and integer confusion API."""
import csv
import io
import json
import numpy as np
import sklearn
from sklearn.metrics import roc_curve,confusion_matrix_at_thresholds
from classifier_threshold_csv import verify


def csv_text(header, rows):
    f=io.StringIO(newline="")
    w=csv.writer(f,lineterminator="\n");w.writerow(header);w.writerows(rows)
    return f.getvalue()


def capture():
    results=[]
    for name,base,should_match in (("ordinary",10,True),("binary64-boundary",2**53,False),
                                  ("large-integer",1_700_000_000_000_000_000,False)):
        scores=np.array([base,base+1,base,base+1],dtype=np.int64)
        labels=np.array([0,1,0,1])
        source=csv_text(["score","label"],zip(scores,labels))
        fpr,tpr,thresholds=roc_curve(labels,scores,drop_intermediate=False)
        rows=[("+inf" if np.isposinf(c) else str(int(c)),round(float(f)*2),round(float(t)*2))
              for c,f,t in zip(thresholds,fpr,tpr)]
        roc=csv_text(["threshold","fp","tp"],rows)
        tn,fp,fn,tp,cuts=confusion_matrix_at_thresholds(labels,scores)
        correct=csv_text(["threshold","fp","tp"],[(str(int(c)),int(f),int(t)) for c,f,t in zip(cuts,fp,tp)])
        if verify(source.encode(),roc.encode(),True)["matched"]!=should_match:
            raise ValueError("unexpected raw ROC result")
        if not verify(source.encode(),correct.encode(),False)["matched"]:
            raise ValueError("native integer matrix result differs")
        results.append({"name":name,"scores_csv":source,"roc_csv":roc,"confusion_csv":correct,
                        "roc_expected_match":should_match})
    return {"version":sklearn.__version__,"cases":results}


if __name__=="__main__":print(json.dumps(capture(),sort_keys=True))
