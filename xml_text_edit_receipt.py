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
