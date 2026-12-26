"""Check the modifier repertoire against Unicode decompositions and the family masters."""
import design_metrics as dm
from contextlib import ExitStack
from pathlib import Path
from xml.etree import ElementTree as ET
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from script_sources import contour
from design_rules import STYLES
import sys
sys.path.insert(0, str(Path('aux').resolve()))
from nks_jobs import ordered
import math, json

def verify(style):
    approved = json.loads(Path("tests/optical-masters.json").read_text())[style]
    maps={int(m.get('code'),0) for m in ET.parse(Path('source',style,'Modifiers.ttx')).iter('map')}
    with ExitStack() as stack:
        catalog={}
        for path in sorted(Path('build/expanded').glob('*-'+style+'.otf')):
            f=stack.enter_context(TTFont(path,lazy=True))
            for cp,name in f.getBestCmap().items():
                catalog.setdefault(cp,(f,name))
        for line in Path('UnicodeData.txt').read_text().splitlines():
            row=line.split(';')
            cp=int(row[0],16)
            if cp not in maps:
                continue
            pos,base=row[5].split()
            assert pos in ('<super>','<sub>')
            f,n=catalog[int(base,16)]
            dest,key=catalog[cp]
            g=f.getGlyphSet()[n]
            width=dm.MONO_ADVANCE if style=='Monospace' else round(dm.P1*round(round(g.width/dm.P1)*.605))
            assert dest['hmtx'][key][0]==width
            a,b=RecordingPen(),RecordingPen()
            g.draw(TransformPen(a,(.605,0,0,.605,(width-.605*g.width)/2 if style=='Monospace' else
                dm.P1*(round(width/dm.P1)-.605*round(g.width/dm.P1))/2,
                (575 if style=='Monospace' and f'{cp:04X}' in approved else 575*(dm.STYLES[style].inherited)) if pos=='<super>' else 0)))
            dest.getGlyphSet()[key].draw(b)
            left,right=contour(a.value),contour(b.value)
            assert left and len(left)==len(right),(style,cp)
            for (op,p),(other,q) in zip(left,right):
                assert op==other and len(p)==len(q) and all(math.dist(x,y)<.01 for x,y in zip(p,q)),(style,cp,op,p,q)
            maps.remove(cp)
        assert not maps
    print(style,'modifier derivations verified')

if __name__=='__main__':
    list(ordered(verify, STYLES))
