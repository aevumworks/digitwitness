"""Capture actual Pydantic JSON number tokens, retaining producer bytes."""
from datetime import timedelta
import json
import pydantic
from pydantic import BaseModel,ConfigDict,TypeAdapter

VALUES=[0,1,-1,1001,-1001,500000,1000000,60000000,7200000000,-7200000000,86400000000,-86400000000]
class Duration(timedelta):pass

def capture():
    cases=[]
    for unit in ("seconds","milliseconds"):
        class Model(BaseModel):
            model_config=ConfigDict(ser_json_temporal=unit)
            duration:timedelta
        adapter=TypeAdapter(timedelta,config=ConfigDict(ser_json_temporal=unit))
        plan={"unit":unit,"rows":[{"id":str(i),"microseconds":v} for i,v in enumerate(VALUES)]}
        for name,constructor in (("builtin",timedelta),("subclass",Duration)):
            for route in ("adapter","model"):
                output=[]
                for i,us in enumerate(VALUES):
                    value=constructor(microseconds=us)
                    if route=="adapter":
                        token=adapter.dump_json(value).decode("ascii")
                    else:
                        raw=Model(duration=value).model_dump_json()
                        prefix='{"duration":'
                        if not raw.startswith(prefix) or not raw.endswith("}"):
                            raise ValueError("unexpected producer shape")
                        token=raw[len(prefix):-1]
                    # Copy the literal numeric token without decoding it to float.
                    output.append('{"id":'+json.dumps(str(i))+',"duration":'+token+'}')
                received='{"rows":['+','.join(output)+']}'
                cases.append({"case":unit+"-"+name+"-"+route,"plan":plan,"received_json":received})
    return {"pydantic":pydantic.__version__,"cases":cases}

if __name__=="__main__":print(json.dumps(capture(),sort_keys=True,indent=2))
