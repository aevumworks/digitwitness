"""Actual minidom zero-count edit behavior after XML serialization."""
import json,sys,hashlib,itertools
from xml.dom import minidom,IndexSizeErr
from xml_text_edit_receipt import splice,review
def replay():
    counts={}
    for text,addition in itertools.product(("ac","aé中","A😀Z",""),("b","<&","🧪","")):
        for offset in range(len(text)+1):
            for count in (0,1,5):
                source=minidom.Document();root=source.createElementNS("urn:fixture","r:root");root.setAttribute("xmlns:r","urn:fixture");source.appendChild(root)
                leaf=source.createElementNS("urn:fixture","r:value");root.appendChild(leaf)
                sibling=source.createElement("untouched");sibling.setAttribute("id","same");sibling.appendChild(source.createTextNode("control"));root.appendChild(sibling)
                node=source.createTextNode(text);leaf.appendChild(node)
                approved=source.toxml(encoding="utf-8");pin=hashlib.sha256(approved).hexdigest()
                for mode in ("native","explicit"):
                    node.data=text
                    try:
                        if mode=="native":node.replaceData(offset,count,addition)
                        else:node.data=splice(text,offset,count,addition)
                        delivered=source.toxml(encoding="utf-8")
                        r=review(approved,delivered,pin,[0],"{urn:fixture}value",offset,count,addition)
                        state="match" if r["matched"] else "different"
                    except IndexSizeErr:state="rejected"
                    key="/".join((mode,"zero_count" if count==0 else "positive_count",state))
                    counts[key]=counts.get(key,0)+1
    return {"python":sys.version.split()[0],"counts":counts,"total":sum(counts.values())}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
