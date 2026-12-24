from pathlib import Path
from fontTools.ttLib import TTFont
import uharfbuzz as hb
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
import sys
from collections import Counter
styles=['Regular','SemiBold','Bold','Italic','Monospace']
samples={"":[["arabic","السَّلَامُ عَلَيْكُمْ"],["hebrew","שָׁלוֹם עוֹלָם"]],"ExtendedIndic":[["devanagari","नमस्ते भारत"],["bengali","বাংলা ভাষা"],["gujarati","ગુજરાતી"],["gurmukhi","ਪੰਜਾਬੀ"],["oriya","ଓଡ଼ିଆ"]],"ExtendedSouth":[["tamil","தமிழ் மொழி"],["telugu","తెలుగు"],["kannada","ಕನ್ನಡ"],["malayalam","മലയാളം"],["sinhala","සිංහල"]],"ExtendedSoutheast":[["thai","ภาษาไทย"],["lao","ພາສາລາວ"],["khmer","ភាសាខ្មែរ"],["myanmar","မြန်မာ"]],"ExtendedCaucasus":[["armenian","Հայերեն"],["georgian","ქართული"]],"ExtendedEthiopic":[["ethiopic","አማርኛ"]]}
def shape(f,t):
 b=hb.Buffer();b.add_str(t);b.guess_segment_properties();hb.shape(f,b)
 return [(i.codepoint,k.x_advance,k.x_offset,k.y_offset) for i,k in zip(b.glyph_infos,b.glyph_positions)]
s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2100 6750"><rect width="100%" height="100%" fill="#fbfaf6"/>']
for row,st in enumerate(styles):
 s.append(f'<text x="35" y="{50+row*1350}" font-family="sans-serif" font-size="30" fill="#006c60">{st}</text>')
 core=hb.Font(hb.Face(Path('build/core/opentype',f'NovaKingstonSans-{st}.otf').read_bytes()))
 def drawing(font,c):
  gid=font.get_nominal_glyph(ord(c))
  assert gid is not None,(st,c)
  pen=RecordingPen()
  font.draw_glyph_with_pen(gid,pen)
  return font.get_glyph_h_advance(gid),pen.value
 for group,texts in samples.items():
  path=Path('build/expanded',f'NovaKingstonSans{group}-{st}.otf')
  f=hb.Font(hb.Face(path.read_bytes()))
  tt=TTFont(path)
  cm=tt.getBestCmap()
  for c in ('N' if group else 'NÑŃŅŇǊǋǸṄṆṈＮƝȠ№Ⓝ🄝🄽🅝🅽'):
   assert drawing(f,c)==drawing(core,c),(st,group,c,'derived N differs from core')
  if not group:
   old=TTFont(Path('build/core/opentype',path.name))
   assert old.getBestCmap().items()<=cm.items()
   assert all(tt['hmtx'][k]==v for k,v in old['hmtx'].metrics.items())
  for lang,text in texts:
   line=shape(f,text)
   assert all(t[0] for t in line),(lang,st,line)
   idx=sum(samples.values(),[]).index([lang,text])
   x,y=30+690*(idx%3),180+187*(idx//3)
   y+=row*1350
   z=min(.049,605/sum(t[1] for t in line))
   for gid,adv,dx,dy in line:
    pen=SVGPathPen(None);f.draw_glyph_with_pen(gid,pen)
    s.append(f'<path fill="#14333b" transform="translate({x+dx*z} {y-dy*z}) scale({z} {-z})" d="{pen.getCommands()}"/>')
    x+=adv*z
   if st=='Monospace':assert all(a in (0,1600) for _,a,_,_ in line),(st,lang,line)
   print(st,lang,len(line),[a for i,a,x,y in line] if st=='Monospace' else '',flush=True)
Path('build/expanded/Script-Review.svg').write_text(''.join(s)+'</svg>')
