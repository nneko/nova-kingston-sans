from release_metadata import check_release_names
import json
import sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from PIL import ImageFont
from design_rules import EDITABLE, require_features
import sys,unicodedata as U,xml.etree.ElementTree as ET
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen,replayRecording
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.perimeterPen import PerimeterPen
from fontTools.svgLib.path import parse_path
import pathops
def outline(f,n):
 p=RecordingPen();f.getGlyphSet()[n].draw(p);return p
def measure(p):
 a=AreaPen(None);q=PerimeterPen(None);p.replay(a);p.replay(q)
 return abs(a.value),abs(2*a.value/q.value)
weights=[]
for s in ['Regular','SemiBold','Bold','Italic','Monospace']:
 name='NovaKingstonSans-'+s+'.otf'
 f=TTFont(Path('build/core/opentype')/name);old=TTFont(Path(sys.argv[1])/name)
 cm=f.getBestCmap()
 assert cm==old.getBestCmap() and f.getGlyphOrder()==old.getGlyphOrder()
 for k in old.reader.keys():
  if k=='GPOS':
   require_features(f)
  elif k=='name':
   check_release_names(old['name'], f['name'], Path(name).stem)
  elif k not in ['CFF ','head','hmtx','hhea','OS/2','post']:assert old.reader[k]==f.reader[k],k
 a,b=[t['CFF '].cff[0].CharStrings for t in (old,f)]
 changed={n for n in f.getGlyphOrder() if a[n].bytecode!=b[n].bytecode}
 expected=set(map(ord,'nñńņňŉƞǹȵṅṇṉrŕŗřȑȓɍṛṟ'))
 expected.update(map(ord,json.loads(Path('tests/fixtures/svg-edits.json').read_text())[s]))
 expected.update(map(ord,EDITABLE))
 from design_rules import check_sources
 check_sources(s)
 sources={}
 for file in (Path('source')/s).glob('*.svg'):
  for g in ET.parse(file).iter():
   if len(g) and g.get('id','').startswith('glyph-'):sources[int(g.get('id')[6:],16)]=g[0].get('d')
 for cp in sorted(expected|set(map(ord,'sStlnra'))):
  p=outline(f,cm[cp]);q=RecordingPen();parse_path(sources[cp],q)
  area,w=measure(p);assert abs(area-measure(q)[0])/area<.0001
  from design_rules import design_units
  path=pathops.Path()
  replayRecording(design_units(p.value,s,cp),path.getPen())
  if s=='Monospace' and chr(cp) in 'òóôõöōŏőǒȍȏȫȭȯȱṍṏṑṓọỏốồổỗộ':
   # The two circular contours have opposite winding to detached marks.
   # Align only the bowl for signed area accounting. Reject intersections.
   contours=list(path.contours)
   assert len(contours)>2 and contours[0].clockwise and not contours[1].clockwise
   body=pathops.Path()
   for contour in contours[:2]:body.addPath(contour)
   body.reverse()
   for mark in contours[2:]:
    assert not mark.clockwise and not len(pathops.op(body,mark,pathops.PathOp.INTERSECTION)),(s,cp)
    body.addPath(mark)
   path=body
  simple=pathops.simplify(path)
  assert len(simple)==len(path) and abs(simple.area-path.area)<1,(s,cp)
  if cp in expected:
   delta=100*(area/measure(outline(old,cm[cp]))[0]-1)
   print(s,'U+%04X'%cp,chr(cp),'ink delta %.4f%%'%delta)
 row=[round(measure(outline(f,cm[ord(c)]))[1],2) for c in 'sStlnra']
 weights.append(row);print(s,len(changed),'changed, equivalent width 2A/P for s S t l n r a',row)
assert all(a<b<c for a,b,c in zip(*weights[:3]))
