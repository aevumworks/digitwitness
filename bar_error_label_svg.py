"""Inspect the exported comparison figure's labelled SVG text coordinates."""
from decimal import Decimal
from xml.etree import ElementTree as ET
from pathlib import Path
import argparse,json
S='{http://www.w3.org/2000/svg}'
TOL=Decimal('0.00002')

def review_figure(raw):
    if type(raw) is not bytes or len(raw)>1024*1024:raise ValueError('bounded SVG required')
    root=ET.fromstring(raw)
    if root.tag!=S+'svg':raise ValueError('SVG root required')
    ids={}
    for node in root.iter():
        ident=node.get('id')
        if ident:
            if ident in ids:raise ValueError('ambiguous group')
            ids[ident]=node
    def text_at(ident,label):
        group=ids.get(ident)
        if group is None or group.tag!=S+'g' or group.get('transform'):raise ValueError('explicit text group required')
        nodes=group.findall(S+'text')
        if len(nodes)!=1 or nodes[0].text!=label:raise ValueError('wrong figure label')
        t=nodes[0]
        x,y=t.get('x'),t.get('y')
        if t.get('transform')!=f'rotate(-0 {x} {y})':raise ValueError('unexpected SVG transform')
        coords=Decimal(x),Decimal(y)
        if not all(v.is_finite() for v in coords):raise ValueError('finite text coordinates required')
        return coords
    # The vertical scale is measured from the exported numeric tick text.
    tick_y=[text_at(f'axis-value-{v}',str(v))[1] for v in (0,10,20,30,40)]
    scale=(tick_y[0]-tick_y[-1])/40
    if scale<=0 or any(abs((tick_y[i]-tick_y[i+1])/10-scale)>TOL for i in range(4)):
        raise ValueError('shared linear scale required')
    pairs=[(text_at(f'native-label-{i}',str(v)),text_at(f'control-label-{i}',str(v))) for i,v in enumerate((10,20,30,40))]
    shift=pairs[0][1][0]-pairs[0][0][0]
    # Source contract: only B and C anchors need move, by 13 and -3
    # displayed SVG y units after multiplication by the shared tick scale.
    expected=(0,13,-3,0)
    errors=[];deltas=[]
    for i,(native,control) in enumerate(pairs):
        delta=control[1]-native[1];deltas.append(str(delta))
        if shift<=0 or abs(control[0]-native[0]-shift)>TOL or abs(delta-scale*expected[i])>TOL:errors.append(i)
    return {'accepted':not errors,'label_pairs':len(pairs),'changed_source_labels':[1,2],
            'different_positions':errors,'svg_y_deltas':deltas,'svg_y_units_per_value':str(scale)}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('svg',type=Path);a=p.parse_args()
    try:
        with a.svg.open('rb') as f:raw=f.read(1024*1024+1)
        r=review_figure(raw)
    except (OSError,ValueError,TypeError,ArithmeticError,ET.ParseError,RecursionError):print(json.dumps({'status':'unavailable'}));return 2
    print(json.dumps(r,sort_keys=True));return int(not r['accepted'])
if __name__=='__main__':raise SystemExit(main())
