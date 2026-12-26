"""Verify native Ogham strokes and archaic numeral values after CFF compilation."""
import design_metrics as dm
from pathlib import Path
import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
import curve_quality, joins, dimples, pinches
import pathops

WEDGES={0x12550:9,0x12559:9,0x1256B:9,0x12574:5,0x12589:1,0x125B6:4,0x125BA:4}
masses={}
for style in ('Regular','SemiBold','Bold','Italic','Monospace'):
    font=hb.Font(hb.Face(Path('build/expanded',f'NovaKingstonSansExtendedLetters-{style}.otf').read_bytes()))
    scale=dm.STYLES[style].inherited
    def check(cp,expected):
        gid=font.get_nominal_glyph(cp)
        assert gid,(style,hex(cp))
        advance=font.get_glyph_h_advance(gid)
        if style=='Monospace':
            assert advance==dm.MONO_ADVANCE
        r=RecordingPen()
        font.draw_glyph_with_pen(gid,r)
        for mod in (joins,dimples,pinches,curve_quality):
            errors=list(mod.scan(r.value))
            assert not errors,(style,hex(cp),mod.__name__,errors[:2])
        shear=.17632698 if style=='Italic' else 0
        p=pathops.Path()
        r.replay(TransformPen(p.getPen(),(1,0,-shear,1,730*scale*shear,0)))
        l,b,h,t=p.bounds
        assert l>=-.01 and h<=advance+.01 and b>=0 and t<=1460*(dm.STYLES[style].inherited)+.001,(style,hex(cp),p.bounds)
        assert len(list(p.contours))==expected,(style,hex(cp))
        assert len(list(pathops.simplify(p).contours))==expected
        masses[style,cp]=abs(p.area)
        return p,advance
    for i in range(29):
        cp=0x1680+i
        p,advance=check(cp,{22:3,23:2,24:9,25:13,26:2}.get(i,1))
        l,_,h,_=p.bounds
        if i!=27:assert abs(l)<.01
        if i!=28:assert abs(h-advance)<.01
        if 1<=i<=20:
            family,index=divmod(i-1,5)
            level=126 if family==3 else 400
            for side in (-1,1):
                ink=[p.contains((x,(730+side*level)*scale)) for x in range(0,advance,4)]
                strokes=sum(a and not b for a,b in zip(ink,[False]+ink))
                assert strokes==(0 if (family,side) in ((0,1),(1,-1)) else index+1),(style,hex(cp),side,strokes)
    for start,total in WEDGES.items():
        for n in range(1,total+1):
            cp=start+n-1
            p,advance=check(cp,n*(3 if start==0x12574 else 2))
            contours=list(p.contours)
            assert sum(c.clockwise for c in contours) in (n,len(contours)-n)
    print(style,'Ogham and wedge checks passed')
for style,cp in masses:
    assert masses['Regular',cp]<masses['SemiBold',cp]<masses['Bold',cp],hex(cp)

from itertools import product
cases=list(range(0x1680,0x169d))
for start,n in WEDGES.items():cases.extend(range(start,start+n))
for style in ['Regular','SemiBold','Bold','Italic','Monospace']:
 font=hb.Font(hb.Face(Path(f'build/expanded/NovaKingstonSansExtendedLetters-{style}.otf').read_bytes()))
 paths={}
 def shape(g,x,y):
  if (g,x,y) not in paths:
   p=pathops.Path();font.draw_glyph_with_pen(g,TransformPen(p.getPen(),(1,0,0,1,x,y)))
   paths[g,x,y]=p
  return paths[g,x,y]
 errors=[]
 for a,b in product(cases,repeat=2):
  buf=hb.Buffer();buf.add_codepoints([a,b]);buf.guess_segment_properties();hb.shape(font,buf)
  assert len(buf.glyph_infos)==2
  first,second=buf.glyph_infos;pa,pb=buf.glyph_positions
  l=shape(first.codepoint,pa.x_offset,pa.y_offset)
  r=shape(second.codepoint,pa.x_advance+pb.x_offset,pb.y_offset)
  if l.bounds[2]<=r.bounds[0]:continue
  area=abs(pathops.op(l,r,pathops.PathOp.INTERSECTION).area)
  if area>.001:errors.append((hex(a),hex(b),area))
 assert not errors, (style,errors[:2])
 print(style,len(cases)**2,"ordered pairs clear")
