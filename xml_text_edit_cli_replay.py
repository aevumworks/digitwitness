"""Independent command-line outcomes on synthetic serialized XML edits."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from xml.dom import minidom

def replay():
    sha=lambda x:hashlib.sha256(x).hexdigest()
    source='<r xmlns="urn:test"><v id="1">A😀Z</v>tail<v>other</v></r>'.encode()
    plan={'source_sha256':sha(source),'path':[0],'qname':'{urn:test}v','offset':2,'count':0,'insertion':'<&中'}
    raw=json.dumps(plan,ensure_ascii=False,sort_keys=True).encode();pin=sha(raw)
    doc=minidom.parseString(source);leaf=doc.documentElement.firstChild.firstChild
    leaf.replaceData(2,0,plan['insertion']);native=doc.toxml(encoding='utf-8')
    leaf.data=leaf.data[:2]+plan['insertion']+leaf.data[2:];fixed=doc.toxml(encoding='utf-8')
    assert b'&lt;&amp;' in fixed
    checks=[('native',source,native,raw,pin,1),('explicit',source,fixed,raw,pin,0),
            ('attribute',source,fixed.replace(b'id="1"',b'id="2"'),raw,pin,1),
            ('tail',source,fixed.replace(b'tail',b'other'),raw,pin,1),
            ('neighbor',source,fixed.replace(b'>other<',b'>changed<'),raw,pin,1),
            ('stale-source',source.replace(b'id="1"',b'id="2"'),fixed,raw,pin,2),
            ('stale-plan',source,fixed,raw,'0'*64,2),('invalid-xml',source,b'<r>',raw,pin,2)]
    for name,mut in [('wrong-qname',dict(plan,qname='v')),('bool-offset',dict(plan,offset=True)),('bad-character',dict(plan,insertion='\x00')),('wrong-leaf',dict(plan,path=[3]))]:
        data=json.dumps(mut).encode();checks.append((name,source,fixed,data,sha(data),2))
    dupe=raw[:-1]+b',"offset":2}';checks.append(('duplicate-field',source,fixed,dupe,sha(dupe),2))
    rows={}
    with tempfile.TemporaryDirectory() as tmp:
        paths=[Path(tmp)/n for n in ('approved.xml','delivered.xml','plan.json')]
        for name,a,b,p,h,want in checks:
            for f,d in zip(paths,(a,b,p)):f.write_bytes(d)
            run=subprocess.run([sys.executable,'-S','-B',str(Path(__file__).with_name('xml_text_edit_receipt.py')),*map(str,paths),'--require-plan-sha256',h],capture_output=True,text=True)
            assert run.returncode==want,(name,run.returncode,run.stderr)
            if want in (0,1):
                receipt=json.loads(run.stdout);assert receipt['matched']==(want==0) and receipt['plan_sha256']==h
                assert receipt['delivered_sha256']==sha(b) and receipt['approved_sha256']==sha(a)
            else:assert not run.stdout
            rows[name]=run.returncode
    return {'python':sys.version.split()[0],'decisions':rows,'total':len(rows)}
if __name__=='__main__':print(json.dumps(replay(),sort_keys=True,indent=2))
