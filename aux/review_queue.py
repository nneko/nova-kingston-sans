"""Recheck each remaining observation against the face it came from."""
import csv
from collections import Counter
from itertools import groupby
from pathlib import Path
import sys
import uharfbuzz as hb
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
sys.path.insert(0,'tests/integration')
from site_evidence import contours,segments
from curve_review import classify
from pinches import inspect
from ast import literal_eval

def review(rows,root):
    for face,items in groupby(rows,key=lambda r:r['Face']):
        if Path(face).name!=face or not face.startswith('NovaKingstonSans'):
            raise ValueError(face)
        file=root/(face+'.otf')
        font=hb.Font(hb.Face(file.read_bytes()))
        with TTFont(file,lazy=True) as t:
            for glyph,sites in groupby(items,key=lambda r:r['Glyph']):
                pen=RecordingPen()
                font.draw_glyph_with_pen(t.getGlyphID(glyph),pen)
                parts=list(contours(pen.value))
                cache={}
                for row in sites:
                    ci=int(row['Contour'])
                    if ci not in cache:
                        cache[ci]=[e for e in segments(parts[ci]) if abs(e[-1]-e[0])>.001]
                    edges=cache[ci]
                    if row['Indicator']=='pinch':
                        # Pinches use .01 and report the outgoing edge, unlike dimples.
                        pt=literal_eval(row['Detail'])
                        ids=[i for i,e in enumerate(edges) if abs(e[-1]-e[0])>.01]
                        candidates=[]
                        for pos,i in enumerate(ids):
                            if i not in map(int,row['Edge'].split(',')):
                                continue
                            four=[edges[ids[(pos+k)%len(ids)]] for k in (-2,-1,0,1)]
                            if pt in inspect(four):
                                candidates.append((i,four))
                        if len(candidates)!=1:
                            yield row,'ambiguous acute opening'
                            continue
                        i,four=candidates[0]
                        yield dict(row,Edge=str(i)),classify(dict(row,Edge='2'),four)
                    else:
                        yield row,classify(row,edges)


