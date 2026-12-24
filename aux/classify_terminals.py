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

def merged(folder, header):
    for file in sorted(folder.glob('*.classified'), key=lambda path:path.stem):
        with file.open(newline='') as stream:
            for row in csv.reader(stream):
                if len(row)!=len(header)+1 or row[0]!=file.stem:
                    raise ValueError(('Invalid face review',file))
                yield dict(zip(header,row)),row[-1]


def classify(root, classified=None):
    from review_queue import review
    tips=set(verified(root))
    with (root/'review.csv').open() as f, (root/'unresolved.csv').open('w',newline='') as o, (root/'verified.csv').open('w',newline='') as v:
        rows=csv.DictReader(f)
        pending=csv.writer(o)
        passed=csv.writer(v)
        header=rows.fieldnames
        if header != 'Face Glyph Indicator Detail Contour Edge Classification'.split():
            raise ValueError('Regenerate review.csv with aux/check-script-geometry.py before classification')
        pending.writerow(header+["Geometry"])
        passed.writerow(header+['Evidence'])
        unresolved=0
        for record,geometry in (review(rows,root) if classified is None else merged(classified,header)):
            row=[record[k] for k in header]
            face,glyph,kind,site=row[:4]
            key=face,glyph,site
            if kind=='reverse' and key in tips:
                tips.remove(key)
                passed.writerow(row+['Tangent semicircular terminal meeting the approved inner K arc'])
            elif kind=='reverse' and row[6]=='exact monotone S':
                passed.writerow(row+['Exact tangent and monotone axes with one change of curvature'])
            elif kind=='dimple' and geometry=='single monotone cubic inflection':
                passed.writerow(row+['Single interior curvature root with monotone axes and positive forward derivative'])
            else:
                pending.writerow(row+[geometry])
                unresolved+=1
    return unresolved

if __name__=='__main__':
    print(classify(Path('build/expanded')),'observations for baseline comparison')
