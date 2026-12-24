"""Separate verified circular terminals from the open review queue. Preserve raw evidence."""
import csv
import sys
from pathlib import Path
import uharfbuzz as hb
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
sys.path.insert(0,'tests/integration')
from capital_curves import round_tip

def verified(root):
    for style in ('SemiBold','Bold'):
        face='NovaKingstonSansExtendedLetters-'+style
        path=root/(face+'.otf')
        font=hb.Font(hb.Face(path.read_bytes()))
        with TTFont(path) as f:
            for c in 'ḰḲḴ':
                gid=font.get_nominal_glyph(ord(c))
                p=RecordingPen()
                font.draw_glyph_with_pen(gid,p)
                for i,(op,a) in enumerate(p.value):
                    if op=='curveTo' and i>=5 and all(q[0]=='curveTo' for q in p.value[i-4:i+1]):
                        if round_tip(p.value,a[-1],style):
                            yield face,f.getGlyphName(gid),str(a[-1])

def classify(root):
    tips=set(verified(root))
    with (root/'review.csv').open() as f, (root/'unresolved.csv').open('w',newline='') as o, (root/'verified.csv').open('w',newline='') as v:
        rows=csv.reader(f)
        pending=csv.writer(o)
        passed=csv.writer(v)
        header=next(rows)
        pending.writerow(header)
        passed.writerow(header+['Evidence'])
        unresolved=0
        for row in rows:
            face,glyph,kind,site=row
            key=face,glyph,site
            if kind=='reverse' and key in tips:
                tips.remove(key)
                passed.writerow(row+['Tangent semicircular terminal meeting the approved inner K arc'])
            else:
                pending.writerow(row)
                unresolved+=1
    return unresolved

if __name__=='__main__':
    print(classify(Path('build/expanded')),'observations still open')
