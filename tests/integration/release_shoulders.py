import design_metrics as metrics
from release_metadata import check_release_names
from height_rules import guides
import sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from PIL import ImageFont
from design_rules import EDITABLE, require_features
from fontTools.pens.recordingPen import RecordingPen,replayRecording
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.areaPen import AreaPen
from pathlib import Path
import pathops,json,sys,csv,math
def parts(g,n,scale=1):
 from fontTools.pens.transformPen import TransformPen
 pen=RecordingPen();g[n].draw(TransformPen(pen,(scale,0,0,scale,0,0)));result=[]
 for op,v in pen.value:
  if op=='moveTo':result.append([])
  result[-1].append((op,v))
 return result
def measure(c):
 b=BoundsPen(None);replayRecording(c,b);p=AreaPen(None);replayRecording(c,p)
 return b.bounds,p.value
def shape(d):
 p=pathops.Path()
 for c in d:replayRecording(c,p.getPen())
 return p
def delta(a,b):return max(abs(u-v) for u,v in zip(a,b))
def stems(d,s):
 k=math.tan(math.radians(10)) if s=='Italic' else 0
 for c in d:
  p=c[0][1][0]
  for op,pts in c[1:]:
   if not pts:continue
   q=pts[-1];x=p[0]-k*p[1];X=q[0]-k*q[1]
   if op=='lineTo' and abs(p[1]-q[1])>250 and abs(x-X)<.02:yield (x,(p[1]+q[1])/2)
   p=q
for s,changed in json.load(open('tests/fixtures/shoulders.json')).items():
 filename='NovaKingstonSans-'+s+'.otf'
 a=TTFont(Path(sys.argv[1])/filename);b=TTFont(Path('build/core/opentype')/filename)
 assert a.getBestCmap()==b.getBestCmap() and a.getGlyphOrder()==b.getGlyphOrder()
 for tag in a.reader.keys():
  if tag=='GPOS':
   require_features(b)
  elif tag=='name':
   check_release_names(a['name'], b['name'], Path(filename).stem)
  elif tag not in ('CFF ','head','hmtx','hhea','OS/2','post'):assert a.reader[tag]==b.reader[tag],tag
 cm=b.getBestCmap();A,B=[t['CFF '].cff[0].CharStrings for t in (a,b)]
 allowed=set(changed)|set(json.loads(Path('tests/fixtures/svg-edits.json').read_text())[s])|EDITABLE
 from design_rules import check_sources
 check_sources(s)
 ag,bg=a.getGlyphSet(),b.getGlyphSet();deviations=[];walls=0
 for c in changed:
  n=cm[ord(c)];before,after=parts(ag,n),parts(bg,n,1/metrics.STYLES[s].inherited);p=shape(after);q=pathops.simplify(p)
  assert len(before)==len(after)==len(q) and abs(p.area-q.area)<1,(s,c)
  if c in EDITABLE or (s=='Monospace' and f'{ord(c):04X}' in json.loads(Path('tests/optical-masters.json').read_text())[s]):
   # Updated masters have a dedicated stroke and derivative test.
   assert all(abs(measure(contour)[1])>1 for contour in after)
   continue
  if c=='ƞ':
   # The tail now descends from the same x-height shoulder as n.
   lo,hi=json.loads(Path('tests/fixtures/attachment-heights.json').read_text())[s][c]
   assert lo<0 and hi==1020 and delta(measure(after[0])[0][1::2],(lo,hi))<.01
   from fontTools.misc.bezierTools import curveLineIntersections
   for y in (190,340,500):
    def spans(contour):
     points=[]
     last=contour[0][1][0]
     for op,vs in contour[1:]:
      end=vs[-1] if vs else contour[0][1][0]
      if op=='curveTo':
       points.extend(p.pt[0] for p in curveLineIntersections((last,*vs),[(-500,y),(2500,y)]))
      elif min(last[1],end[1])<=y<max(last[1],end[1]):
       points.append(last[0]+(end[0]-last[0])*(y-last[1])/(end[1]-last[1]))
      last=end
     points.sort()
     assert len(points)==4
     return [points[1]-points[0],points[3]-points[2]]
    # ƞ retains the scaled legacy shoulder. Compare like design units.
    reference=parts(ag,cm[ord('n')])[0] if s=='Monospace' else parts(bg,cm[ord('n')],1/metrics.P1)[0]
    for x,z in zip(spans(after[0]),spans(reference)):
     assert .92*z<=x<=1.08*z, (
      f'{s} U+{ord(c):04X} {c} shoulder at y={y} | measured {x}, '
      f'expected {z} within 8%, reference {"legacy n" if s=="Monospace" else "P1 n"}')
   continue
  if c in 'ņ':
   # The detached comma replaces a cedilla. Compare the body to n, the
   # isolated punctuation to the other approved comma-below forms.
   body=[part for part in after if measure(part)[0][3]>0]
   mark=[part for part in after if measure(part)[0][3]<0]
   assert len(body)==len(mark)==1
   assert abs(measure(body[0])[1]-measure(parts(bg,cm[ord('n')],1/metrics.STYLES[s].inherited)[0])[1])<1
   assert -150<measure(mark[0])[0][3]<-55
   continue
  for old,new in zip(before,after):
   u,w=measure(old);v,z=measure(new)
   assert w*z>0 and delta(guides(ord(c),u[1::2]) if u[3]>210 and u[1]<850 else u[1::2],v[1::2])<.01,(s,c,u,v)
   if w>0:assert abs(w-z)<1,(s,c,w,z)
  for x,y in stems(before,s):
   k=math.tan(math.radians(10)) if s=='Italic' else 0
   X=[]
   for part in after:
    p=part[0][1][0]
    for op,pts in part[1:]:
     if op=="closePath":op,pts="lineTo",part[0][1]
     if not pts:continue
     q=pts[-1]
     if op=='lineTo' and min(p[1],q[1])<y<max(p[1],q[1]):X.append(p[0]+(q[0]-p[0])*(y-p[1])/(q[1]-p[1])-y*k)
     p=q
   assert X and min(abs(t-x) for t in X)<.025,(s,c,x,y,X)
   walls+=1
 print(s,len(changed),'changed,',walls,'stem edges checked, counters and baseline preserved',flush=True)
