"""Actual SDK parser and SDK coercion vs explicit offset lexeme admission."""
import json,itertools,sys
from collections import Counter
from datetime import datetime,timedelta,timezone
import openai
from openai._utils._datetime_parse import parse_datetime
from openai._models import construct_type
from offset_admission_receipt import admit,review

def run():
    counts=Counter();examples={};base='2026-01-01T00:00:00';local=datetime(2026,1,1)
    funcs={'sdk_parser':parse_datetime,'sdk_coerce':lambda s:construct_type(value=s,type_=datetime),'stdlib':datetime.fromisoformat}
    for sign,h,m,colon in itertools.product(('+','-'),range(26),range(100),(True,False)):
        raw=f'{base}{sign}{h:02d}{":" if colon else ""}{m:02d}'
        valid=h<=23 and m<=59 and not (sign=='-' and h==m==0)
        expected=None
        try:expected=admit(raw)
        except ValueError:assert not valid
        if valid:
            off=(60*h+m)*(-1 if sign=='-' else 1);assert expected['offset_minutes']==off and expected['utc']==(local-timedelta(minutes=off)).replace(tzinfo=timezone.utc).isoformat()
        for mode,func in funcs.items():
            try:r=func(raw)
            except (ValueError,OverflowError):state='rejected'
            else:
                if type(r) is not datetime:state='unparsed'
                elif not valid:state='normalized_out_of_profile'
                else:
                    observed={'source_sha256':expected['source_sha256'],'offset_minutes':int(r.utcoffset().total_seconds()/60),'utc':r.astimezone(timezone.utc).isoformat()}
                    state='match' if review(raw,observed)['matched'] else 'different'
            key=f'{mode}/{"valid" if valid else "invalid"}/{state}';counts[key]+=1
            if state=='normalized_out_of_profile' and m>=60:examples.setdefault(mode,{'input':raw,'output':r.isoformat()})
    # Additional explicitly excluded profile cases are not all SDK bugs.
    edge={}
    for raw in (base+'Z',base+'+05:30',base+'+05:75',base+'+0575',base+'-05:99',base+'-00:00',base+'+05',base+'Z\n','2026-02-30T00:00:00Z','2026-01-01T00:00:60Z','2026-01-01T00:00:00.1234567Z','0'):
        try:admit(raw);state='admitted'
        except (ValueError,OverflowError):state='refused'
        edge[raw]=state
    return {'openai':openai.__version__,'python':sys.version.split()[0],'lexemes':10400,'actual_parser_calls':sum(counts.values()),'counts':dict(counts),'examples':examples,'profile_edges':edge}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
