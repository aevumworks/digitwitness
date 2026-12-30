"""Actual Node round-trip of literal synthetic tool-schema arrays, no SDK/API."""
import hashlib
import json
import subprocess

from json_enum_receipt import review

SOURCE=b'''{"parameters":{"properties":{"id":{"enum":[9007199254740991,9007199254740992,9007199254740993,-9007199254740993,18446744073709551615,7,"9007199254740993",true,null]},"a/b~c":{"enum":[0.1234567890123456789,1e-400,1e400,42.00,42,false,"42"]}}}}'''
POINTERS=["/parameters/properties/id/enum","/parameters/properties/a~1b~0c/enum"]


def replay():
    # The reviver preserves source lexemes only for numbers in these
    # generated data-only fixtures, not arbitrary user inputs or code.
    scripts={
        "ordinary":"JSON.stringify(JSON.parse(process.argv[1]))",
        "source_numbers":"JSON.stringify(JSON.parse(process.argv[1],(k,v,c)=>typeof v==='number'?JSON.rawJSON(c.source):v))",
    }
    result={}
    for name,expression in scripts.items():
        actual=subprocess.check_output(["node","-e",f"process.stdout.write({expression})",SOURCE.decode()],timeout=10)
        result[name]=review(SOURCE,actual,hashlib.sha256(SOURCE).hexdigest(),POINTERS)
    if result["ordinary"]["matched"] or not result["source_numbers"]["matched"]:
        raise RuntimeError("native numeric declaration contrast unavailable")
    return {"cases":result,"node":subprocess.check_output(["node","--version"],text=True).strip(),"api_called":False}


if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
