"""Real pandas positional reassignment: same group totals, wrong members."""
import hashlib
import json
from tempfile import TemporaryDirectory
from pathlib import Path
import pandas as pd
from grouped_membership_receipt import review
from grouped_integer_table import export,review as aggregate_review

def replay():
    df=pd.DataFrame({"id":["001","002","003","004"],"team":["B","A","B","A"],"period":["2026"]*4,"cents":[10,10,20,20]})
    source=df.to_csv(index=False,lineterminator="\n").encode();pin=hashlib.sha256(source).hexdigest()
    broken=df.copy()
    # Sorting the lookup and resetting its index before aligning by index loses row identity.
    broken["team"]=df.sort_values(["cents","team"])["team"].reset_index(drop=True)
    bad=broken.to_csv(index=False,lineterminator="\n").encode()
    with TemporaryDirectory() as tmp:
        summary=Path(tmp)/"summary.csv"
        export(bad,hashlib.sha256(bad).hexdigest(),["team","period"],"cents",summary)
        aggregate=aggregate_review(source,summary.read_bytes(),pin,["team","period"],"cents")
    actual=review(source,bad,pin,"id",["team","period"],"cents")
    fixed=df.drop(columns="team").merge(df[["id","team"]],on="id",validate="one_to_one")[["id","team","period","cents"]]
    exact=review(source,fixed.to_csv(index=False,lineterminator="\n").encode(),pin,"id",["team","period"],"cents")
    assert aggregate["matched"] and not actual["matched"] and exact["matched"] and len(actual["different_rows"])==4
    return {"pandas":pd.__version__,"rows":4,"aggregate_matches_wrong_members":aggregate["matched"],
            "wrong_member_count":len(actual["different_rows"]),"identity_join_matches":exact["matched"]}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
