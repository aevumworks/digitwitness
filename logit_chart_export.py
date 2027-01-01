"""Render a pinned local probability series with endpoint gaps, not invented tails."""
import argparse
import hashlib
import io
import json
import math
import os
from pathlib import Path
import tempfile

from logit_extent_receipt import logit_extent


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_plan(data, expected):
    if len(data) > 8 * 1024 * 1024 or sha(data) != expected:
        raise ValueError('source exceeds budget or SHA-256 mismatch')
    values = json.loads(data)
    if type(values) is not list or not 2 <= len(values) <= 100_000:
        raise ValueError('expected 2..100000 numeric probabilities')
    bounds = logit_extent(values)
    return values, bounds


def render(data, expected):
    values, bounds = read_plan(data, expected)
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from PIL import Image
    fig = Figure(figsize=(8, 4.5), dpi=120, facecolor='#f7f9fc')
    canvas = FigureCanvasAgg(fig)
    ax = fig.add_axes((.24, .21, .70, .65), facecolor='white')
    zero_indices = [i for i,p in enumerate(values) if p == 0]
    one_indices = [i for i,p in enumerate(values) if p == 1]
    plotted = [float(p) if 0 < p < 1 else math.nan for p in values]
    line, = ax.plot(range(len(values)), plotted, color='#24658b', lw=1.8, marker='.', markersize=3)
    ax.set_yscale('logit')
    ax.set_ylim(bounds.lower, bounds.upper)
    ax.set_xlim(-0.5, len(values)-0.5)
    ax.set_xlabel('Source row index (0-based)')
    ax.set_ylabel('Probability (logit)')
    ax.grid(axis='y', color='#dce6ef', linewidth=.7)
    fig.text(.24,.93,'Interior probability samples',fontsize=17,weight='bold',color='#18334a')
    fig.text(.24,.06,f'{bounds.interior} interior samples | {bounds.zeros} exact zeros | {bounds.ones} exact ones',fontsize=11,color='#18334a')
    fig.text(.24,.026,'Exact endpoints have no finite logit and are omitted, not clipped.',fontsize=9,color='#556577')
    canvas.draw()
    renderer=canvas.get_renderer()
    labels=[ax.yaxis.label, ax.xaxis.label]
    for axis, limits in ((ax.xaxis, ax.get_xlim()), (ax.yaxis, ax.get_ylim())):
        for tick in axis.get_major_ticks()+axis.get_minor_ticks():
            if limits[0] <= tick.get_loc() <= limits[1]:
                labels.extend((tick.label1, tick.label2))
    for label in labels:
        bbox=label.get_window_extent(renderer)
        if label.get_visible() and label.get_text() and (bbox.x0 < 0 or bbox.y0 < 0 or bbox.x1 > 960 or bbox.y1 > 540):
            raise ValueError(f"axis text falls outside delivered raster: {label.get_text()} {bbox.bounds}")
    actual=list(map(float,line.get_ydata()))
    if len(actual) != len(values) or not all((math.isnan(a) if p in (0,1) else a == p) for a,p in zip(actual,values)):
        raise ValueError("renderer altered source samples or endpoint gaps")
    lo,hi=map(float,ax.get_ylim())
    if not 0 < lo < hi < 1 or not all(lo<=p<=hi for p in values if 0<p<1):
        raise ValueError('renderer limits failed interior coverage')
    buffer=io.BytesIO()
    canvas.print_png(buffer)
    png=buffer.getvalue()
    with Image.open(io.BytesIO(png)) as decoded:
        decoded.load()
        if decoded.format != 'PNG' or decoded.size != (960,540):
            raise ValueError('unexpected output dimensions or format')
    report=dict(source_sha256=expected,png_sha256=sha(png),rows=len(values),interior=bounds.interior,
                zeros=zero_indices,ones=one_indices,limits=[lo,hi],size=[960,540])
    return png,report


def export(source, expected, destination):
    source=Path(source); destination=Path(destination)
    if destination.suffix.lower() != '.png' or destination.exists():
        raise ValueError('new .png destination required')
    with source.open('rb') as f:
        data=f.read(8*1024*1024+1)
    png,report=render(data,expected)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        staged=Path(temp)/'verified.png'; staged.write_bytes(png)
        if sha(staged.read_bytes()) != report['png_sha256']:
            raise ValueError('staged PNG mismatch')
        os.link(staged,destination)  # publish only a verified new file
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source');p.add_argument('destination');p.add_argument('--source-sha256',required=True)
    args=p.parse_args()
    try:
        print(json.dumps(export(args.source,args.source_sha256,args.destination),sort_keys=True))
        return 0
    except (OSError,ValueError,TypeError) as exc:
        p.exit(2,f'{exc}\n')

if __name__=='__main__':
    raise SystemExit(main())
