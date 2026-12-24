import re,base64,io
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
from xml.etree import ElementTree as ET
s=Path('docs/Specification.html').read_text()
assert 'id="system"' in s and '#system:checked~main' in s
fonts=re.findall('data:font/woff;base64,([A-Za-z0-9+/=]+)',s)
assert len(fonts)==5
for v,style in zip(fonts,['Regular','Bold','SemiBold','Italic','Monospace']):
 f=TTFont(io.BytesIO(base64.b64decode(v)),checkChecksums=2)
 o=TTFont('build/core/opentype/NovaKingstonSans-'+style+'.otf')
 assert f['name'].getDebugName(6)==o['name'].getDebugName(6)
 def draw(t,c):
  p=RecordingPen();t.getGlyphSet()[t.getBestCmap()[ord(c)]].draw(p);return p.value
 from design_rules import EDITABLE
 for c in 'BNKingstonÉSsğś#$47ƞƟƠơƢƣŖŗĢĶķĻļŅņÇçĘę':
  assert draw(f,c) and draw(o,c)
  if c in 'BNKƞƟƠơƢƣŖŗĢĶķĻļŅņÇçĘę' or c not in EDITABLE:assert draw(f,c)==draw(o,c)
 print(style,len(f.getBestCmap()),'embedded family sample verified')
for diagram in re.findall('<svg .*?</svg>',s,re.S):ET.fromstring(diagram)

assert 'href="#paragraphs"' in s and s.count('id="paragraphs"')==1
assert 'tests/results/paragraphs.html' not in s
samples=re.findall(r'<p class="reading ([a-z]+)">(.*?)</p>',s)
assert [k for k,t in samples]==['regular','semibold','bold','italic','mono']
assert len({t for k,t in samples})==1

assert '../tests/results/' not in s
for target in re.findall(r'href="#([^"]+)"',s):
 assert s.count('id="'+target+'"')==1,target

header=s.split('<header>',1)[1].split('</svg>',1)[0]
assert header.count('stroke="#cc5b32"')==10
assert '#cc5b32' not in Path('docs/banner.svg').read_text()

# Include nested transforms and actual curve extrema in the clipping check.
from fontTools.pens.boundsPen import BoundsPen
from fontTools.misc.transform import Identity
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path
from pathlib import Path
import re,sys,xml.etree.ElementTree as ET
def scan(svg):
 p=BoundsPen(None)
 def walk(el,m):
  for op,arg in re.findall(r'(\w+)\(([^)]+)\)',el.get('transform','')):
   v=[float(x) for x in re.split('[ ,]+',arg.strip())]
   m=m.transform(v) if op=='matrix' else getattr(m,op)(*v)
  if el.tag.endswith('}path'):parse_path(el.get('d'),TransformPen(p,m))
  for sub in el:walk(sub,m)
 walk(ET.fromstring(svg),Identity)
 return p.bounds

for svg in [Path("docs/banner.svg").read_text(), *re.findall("<svg .*?</svg>",s,re.S)]:
    element=ET.fromstring(svg)
    x,y,w,h=map(float,element.get("viewBox").split())
    left,top,right,bottom=scan(svg)
    assert x<=left and y<=top and right<=x+w and bottom<=y+h,element.get("aria-label")

# Static reference plates must show the same outlines as the shipped design.
sys.path.insert(0,str(Path('aux').resolve()))
from construction import face, glyph
for style in ('Regular','SemiBold','Bold','Italic','Monospace'):
    label=style+' ƞƟƠơƢƣ ŖĶ Çç Ęę'
    plates=[v for v in re.findall('<svg .*?</svg>',s,re.S) if 'aria-label="'+label+'"' in v]
    assert len(plates)==1,label
    paths=re.findall(' d="([^"]*)"',plates[0])
    font=face(Path('build/core/opentype/NovaKingstonSans-'+style+'.otf'))
    letters=label.split(' ',1)[1].replace(' ','')
    assert len(paths)==len(letters)
    for c,d in zip(letters,paths):
        assert ' d="'+d+'"' in glyph(font,c,0,0,1),(style,c,'stale reference plate')

# Navigation follows the published reading order, including generated plates.
guide = re.search(r'<nav aria-label="Style guide">(.*?)</nav>',s,re.S)
assert guide
sections = re.findall(r'<section id="([^"]+)"',s)
assert sections and re.findall(r'href="#([^"]+)"',guide[1]) == sections
assert len(sections) == len(set(sections))

# Fixed origins from an older design can squeeze RM even with correct kerning.
import uharfbuzz as hb
for style,word in [('Regular','HANNAH'),('SemiBold','ANnÑŃŇ'),('Regular','NHRMK'),('Bold','NHRMK')]:
    plate = s.split('aria-label="'+style+' '+word+'"',1)[1].split('</svg>',1)[0]
    origins = re.findall(r'<path transform="translate\(([-.0-9]+) [^. )]+\.?[0-9]*\) scale\(([.0-9]+) ',plate)
    buf = hb.Buffer()
    buf.add_str(word)
    buf.guess_segment_properties()
    hb.shape(face(Path('build/core/opentype/NovaKingstonSans-'+style+'.otf')),buf)
    assert len(origins)==len(buf.glyph_positions)==len(word)
    advance=0
    for (x,z),pos in zip(origins,buf.glyph_positions):
        assert abs(float(x)-float(origins[0][0])-float(z)*(advance+pos.x_offset))<.002,(style,word,x)
        advance+=pos.x_advance
