"""Independent UTF-8 XML leaf-text splice receipt with exact semantic tree scope."""
import hashlib,re
import xml.etree.ElementTree as ET

def splice(text,offset,count,insertion):
    if type(text) is not str or type(insertion) is not str or type(offset) is not int or type(count) is not int or not 0<=offset<=len(text) or count<0:
        raise ValueError("explicit code-point edit range")
    return text[:offset]+insertion+text[offset+count:]

def parse(raw):
    if type(raw) is not bytes or not 1<=len(raw)<=2*1024*1024:
        raise ValueError("bounded XML")
    text=raw.decode("utf8")
    if text.startswith("<?xml"):
        m=re.match(r'<\?xml version=["\']1\.0["\'](?: encoding=["\']utf-8["\'])?\?>',text,re.I)
        if not m:raise ValueError("unsupported XML declaration")
        text=text[m.end():]
    # Scope: plain UTF-8 element tree, no DTD, comments, CDATA or processing instructions.
    if "<!" in text or "<?" in text or "\x00" in text:
        raise ValueError("unsupported XML construct")
    root=ET.fromstring(raw)
    if sum(1 for _ in root.iter())>10000:raise ValueError("element budget")
    return root

def review(approved,delivered,pin,path,qname,offset,count,insertion):
    if hashlib.sha256(approved).hexdigest()!=pin:raise ValueError("approved source digest")
    a,b=parse(approved),parse(delivered)
    if type(path) is not list or len(path)>32 or any(type(x) is not int or x<0 for x in path):
        raise ValueError("explicit child ordinals")
    leaf=a
    for i in path:
        if i>=len(leaf):raise ValueError("approved child ordinal")
        leaf=leaf[i]
    if leaf.tag!=qname or len(leaf):raise ValueError("approved leaf identity")
    expected=splice(leaf.text or "",offset,count,insertion)
    leaf.text=expected or None
    def record(node):
        # Iterative comparison avoids recursion on unrelated deep trees.
        rows=[];stack=[node]
        while stack:
            e=stack.pop();rows.append((e.tag,sorted(e.attrib.items()),e.text or "",e.tail or "",len(e)))
            stack.extend(reversed(e))
        return rows
    ar,br=record(a),record(b)
    return {"matched":ar==br,"approved_sha256":pin,"delivered_sha256":hashlib.sha256(delivered).hexdigest(),
            "expected_nodes":len(ar),"observed_nodes":len(br),
            "different_positions":[i for i,(x,y) in enumerate(zip(ar,br)) if x!=y]}


def verify_plan(approved,delivered,plan_bytes,plan_pin):
    import json
    if type(plan_bytes) is not bytes or not 1<=len(plan_bytes)<=256*1024 or hashlib.sha256(plan_bytes).hexdigest()!=plan_pin:
        raise ValueError("approved plan digest or size")
    def unique(items):
        result={}
        for k,v in items:
            if k in result:raise ValueError("duplicate plan key")
            result[k]=v
        return result
    def invalid(_):raise ValueError("nonfinite plan field")
    plan=json.loads(plan_bytes.decode('utf8'),object_pairs_hook=unique,parse_constant=invalid)
    if type(plan) is not dict or set(plan)!={'source_sha256','path','qname','offset','count','insertion'}:
        raise ValueError("explicit edit plan")
    if type(plan['source_sha256']) is not str or not re.fullmatch('[0-9a-f]{64}',plan['source_sha256']):raise ValueError("source digest")
    if type(plan['qname']) is not str or not 1<=len(plan['qname'])<=4096:raise ValueError("leaf name")
    insertion=plan['insertion']
    if type(insertion) is not str or len(insertion)>65536 or any(not (ord(c) in (9,10,13) or 32<=ord(c)<=0xd7ff or 0xe000<=ord(c)<=0xfffd or 0x10000<=ord(c)<=0x10ffff) for c in insertion):
        raise ValueError("XML 1.0 insertion text")
    return review(approved,delivered,plan['source_sha256'],plan['path'],plan['qname'],plan['offset'],plan['count'],insertion)|{'plan_sha256':plan_pin}


def main():
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('approved',type=Path);p.add_argument('delivered',type=Path);p.add_argument('plan',type=Path)
    p.add_argument('--require-plan-sha256',required=True);a=p.parse_args()
    def read(path,limit):
        with path.open('rb') as f:return f.read(limit+1)
    try:
        result=verify_plan(read(a.approved,2*1024*1024),read(a.delivered,2*1024*1024),read(a.plan,256*1024),a.require_plan_sha256)
    except (OSError,ValueError,ET.ParseError,RecursionError,OverflowError):
        p.exit(2,'XML edit evidence unavailable\n')
    print(json.dumps(result,sort_keys=True));return int(not result['matched'])

if __name__=='__main__':raise SystemExit(main())
