from pathlib import Path
import json,hashlib,sys
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from PIL import ImageFont
from functools import lru_cache
phrase='The quick brown fox jumps over the lazy dog.'
proof=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1490 1570"><rect width="100%" height="100%" fill="#faf9f5"/>']
def label(x,y,t,size=20):
 proof.append(f'<text x="{x}" y="{y}" font-family="Helvetica,Arial,sans-serif" font-size="{size}" fill="#006d66">{t}</text>')
version=json.loads(Path('source/Regular/dictionary.json').read_text())['version']
label(46,55,f'Nova Kingston Sans   /   {version}     •     Latin spacing',32)
label(46,107,'01    Base spacing (kerning disabled)')
label(760,107,'02    Optical spacing (kerning enabled)')
for i,(s,h) in enumerate(json.load(open('tests/fixtures/outlines.json')).items()):
 p=Path('build/core/opentype')/('NovaKingstonSans-'+s+'.otf')
 f=TTFont(p)
 from design_rules import shape,require_features
 import uharfbuzz as hb
 require_features(f)
 font=hb.Font(hb.Face(p.read_bytes()))
 cm=f.getBestCmap();g=f.getGlyphSet()
 mono=s=='Monospace'
 from clearance import distances,gaps,vector_gaps
 pairs=distances(p,s,phrase.split()+['brown','NIN','OT','morning','lt','tt','Ty','ld'])
 assert min(vector_gaps(p,pairs,400))[0]>0
 assert min(gaps(p,pairs,400))[0]>0
 Y=160+278*i
 label(46,Y,s,23)
 def draw(text,x,y,size,on):
  cursor=0
  for gid,width,offset in shape(font,text,bool(on)):
   n=f.getGlyphName(gid);pen=SVGPathPen(g);g[n].draw(pen)
   scale=size/2000
   proof.append(f'<path fill="#172835" transform="translate({x+(cursor+offset)*scale} {y}) scale({scale} {-scale})" d="{pen.getCommands()}"/>')
   cursor+=width
  return cursor
 for on,x in enumerate([46,760]):
  draw('brown',x,Y+115,140,on)
  draw('jumps   lazy   dog.',x,Y+174,43,on)
 before=draw(phrase,46,Y+231,37,True)
 assert (before==sum(g[cm[ord(c)]].width for c in phrase))==mono
if '--proof' in sys.argv:
 with open('tests/results/spacing.svg','x') as out:out.write(''.join(proof)+'</svg>')
