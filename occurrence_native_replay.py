"""Expand invented timed ICS fixtures with the native library; test downstream keys."""
from datetime import datetime,timezone,timedelta
import hashlib,importlib.metadata,json,subprocess,sys,tempfile
from pathlib import Path
from icalendar import Calendar
import recurring_ical_events
from occurrence_receipt import review

def row(uid,rid,start,end):
    return {"uid":uid,"recurrence_id":rid,"start":start,"end":end}
def t(day,h):return f"2026-03-{day:02}T{h:02}:00:00Z"
def event(uid,fields):
    return ["BEGIN:VEVENT","UID:"+uid,"DTSTAMP:20260201T000000Z",*fields,"END:VEVENT"]
def calendar(events):
    return "\r\n".join(["BEGIN:VCALENDAR","VERSION:2.0","PRODID:-//Fixture//EN",*events,"END:VCALENDAR",""])
def fixtures():
    e=event("a",["DTSTART;TZID=America/New_York:20260306T090000","DTEND;TZID=America/New_York:20260306T100000","RRULE:FREQ=DAILY;COUNT=4"])
    moved=event("a",["RECURRENCE-ID;TZID=America/New_York:20260307T090000","DTSTART;TZID=America/New_York:20260308T090000","DTEND;TZID=America/New_York:20260308T100000"])
    expected=[row("a",t(6,14),t(6,14),t(6,15)),row("a",t(7,14),t(8,13),t(8,14)),row("a",t(8,13),t(8,13),t(8,14)),row("a",t(9,13),t(9,13),t(9,14))]
    yield "moved_across_dst_overlap",calendar(e+moved),expected
    yield "excluded_occurrence",calendar(e[:-1]+["EXDATE;TZID=America/New_York:20260309T090000","END:VEVENT"]+moved),expected[:-1]
    separate=event("a",["RECURRENCE-ID;TZID=America/New_York:20260307T090000","DTSTART;TZID=America/New_York:20260307T100000","DTEND;TZID=America/New_York:20260307T110000"])
    yield "moved_without_overlap",calendar(e+separate),[expected[0],row("a",t(7,14),t(7,15),t(7,16)),expected[2],expected[3]]
    simple=["DTSTART:20260306T140000Z","DTEND:20260306T150000Z"]
    yield "two_series_same_start",calendar(event("a",simple)+event("b",simple)),[row(x,t(6,14),t(6,14),t(6,15)) for x in ("a","b")]
def iso(v):return v.astimezone(timezone.utc).isoformat().replace("+00:00","Z")
def dump(v):return json.dumps(v,sort_keys=True,separators=(",",":")).encode()

def main():
    results=[]
    with tempfile.TemporaryDirectory(prefix="occurrence-identity-") as td:
        root=Path(td)
        for name,raw,wanted in fixtures():
            c=Calendar.from_ical(raw)
            events=recurring_ical_events.of(c).between(datetime(2026,3,5,tzinfo=timezone.utc),datetime(2026,3,11,tzinfo=timezone.utc))
            observed=[row(str(e.get("UID")),iso(e.decoded("RECURRENCE-ID")),iso(e.decoded("DTSTART")),iso(e.decoded("DTEND"))) for e in events]
            observed=sorted(observed,key=lambda x:(x["uid"],x["recurrence_id"]))
            by_start=list({x["start"]:x for x in observed}.values())
            by_uid=list({x["uid"]:x for x in observed}.values())
            # Another tempting incorrect adapter: replace original recurrence identity with scheduled start;
            # collisions get silently collapsed by UID + scheduled start.
            rekey=list({(x["uid"],x["start"]):{**x,"recurrence_id":x["start"]} for x in observed}.values())
            shifted=[]
            for x in observed:
                if name!="two_series_same_start" and x["start"]>=t(8,0):
                    shifted.append({**x,**{k:iso(datetime.fromisoformat(x[k].replace("Z","+00:00"))+timedelta(hours=1)) for k in ("start","end")}})
                else:shifted.append(x)
            for route,actual in [("native",observed),("dedup_current_start",by_start),("dedup_uid",by_uid),("replace_original_identity",rekey),("fixed_offset_after_dst",shifted)]:
                a=dump(wanted);b=dump(actual);pin=hashlib.sha256(a).hexdigest()
                r=review(a,b,pin)
                if route=="native":assert r["matches"],(name,r)
                if route=="dedup_current_start" and name!="moved_without_overlap":assert not r["matches"]
                if name=="moved_without_overlap" and route=="replace_original_identity":assert not r["matches"] and r["expected_count"]==r["actual_count"]
                if name!="two_series_same_start" and route=="fixed_offset_after_dst":assert r["time_changed"] and r["expected_count"]==r["actual_count"]
                approved=root/"approved.json";delivered=root/"delivered.json";approved.write_bytes(a);delivered.write_bytes(b)
                p=subprocess.run([sys.executable,"-S","-B",str(Path(__file__).with_name("occurrence_receipt.py")),str(approved),str(delivered),"--require-approved-sha256",pin],capture_output=True,timeout=10)
                assert p.returncode==int(not r["matches"]) and json.loads(p.stdout)==r
                results.append({"case":name,"route":route,"expected":wanted,"actual":actual,"receipt":r})
    print(json.dumps({"icalendar":importlib.metadata.version("icalendar"),"recurring_ical_events":importlib.metadata.version("recurring-ical-events"),"dateutil":importlib.metadata.version("python-dateutil"),"cases":results},sort_keys=True,indent=2))
if __name__=="__main__":main()
