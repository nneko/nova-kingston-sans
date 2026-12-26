import re,base64,io,sys
sys.path.insert(0,"aux")

from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
from xml.etree import ElementTree as ET
s=Path('build/docs/Specification.html').read_text()
assert 'id="system"' in s and '#system:checked~main' in s
assert 'font-size:18px;line-height:1.6' in s
assert '#paragraphs .reading{font-size:1em;' in s
assert 'style="background:#fffaf1"' not in s
assert 'data-proof="published"' in s and 'size-adjust:' not in s
assert 'mono-preview' not in s and '<!--proof:' not in s
fonts=re.findall('data:font/woff;base64,([A-Za-z0-9+/=]+)',s)
assert len(fonts)==5
# Both pages must include the same generated artwork, metrics, prose and CSS.
repo=Path('build/docs/repository')
linked=(repo/'Specification.html').read_bytes()
assert b'data:font/' not in linked and b'../build/' not in linked
for style in ('Regular','Bold','SemiBold','Italic','Monospace'):
 asset='fonts/NovaKingstonSans-'+style+'.woff'
 assert linked.count(asset.encode())==1,asset
 linked=linked.replace(asset.encode(),b'data:font/woff;base64,'+base64.b64encode((repo/asset).read_bytes()))
assert linked==Path('build/docs/Specification.html').read_bytes(), 'Repository specification differs from portable page'
del linked
from spec_fonts import runs, repertoire, PROBES
import uharfbuzz as hb
parts = runs(s)
points = repertoire(parts)

def shaped(font, names, text):
 buf=hb.Buffer()
 buf.add_str(text)
 buf.guess_segment_properties()
 hb.shape(font,buf)
 return [(names[g.codepoint],g.cluster,p.x_advance,p.y_advance,p.x_offset,p.y_offset)
         for g,p in zip(buf.glyph_infos,buf.glyph_positions)]

for v,style in zip(fonts,['Regular','Bold','SemiBold','Italic','Monospace']):
 raw=base64.b64decode(v,validate=True)
 path=Path('build/woff/NovaKingstonSans-'+style+'.woff')
 full=TTFont(path,checkChecksums=2)
 assert len(raw)<path.stat().st_size,style
 f=TTFont(io.BytesIO(raw),checkChecksums=2)
 o=TTFont('build/opentype/NovaKingstonSans-'+style+'.otf')
 assert f['OS/2'].sxHeight == (1020 if style=='Monospace' else 1102)
 assert full.getBestCmap()==o.getBestCmap()
 assert full['hmtx'].metrics==o['hmtx'].metrics
 assert full['OS/2'].sxHeight==f['OS/2'].sxHeight
 if style=='Monospace':assert all(w in (0,1240) for w,_ in full['hmtx'].metrics.values())
 assert f['name'].getDebugName(6)==full['name'].getDebugName(6)==o['name'].getDebugName(6)
 assert f['head'].unitsPerEm==o['head'].unitsPerEm
 cmap=f.getBestCmap()
 original=o.getBestCmap()
 assert all(ord(c) in cmap for c in PROBES)
 assert points.intersection(original)<=set(cmap),style
 assert all(original.get(cp)==name for cp,name in cmap.items()),style
 fg,og=f.getGlyphSet(),o.getGlyphSet()
 def draw(gs,name):
  p=RecordingPen();gs[name].draw(p);return p.value
 for name in f.getGlyphOrder():
  assert f['hmtx'][name]==o['hmtx'][name],(style,name)
  assert draw(fg,name)==draw(og,name),(style,name)
 for c in PROBES:assert draw(fg,cmap[ord(c)]),(style,c)
 f.flavor=None
 sfnt=io.BytesIO()
 f.save(sfnt)
 small=hb.Font(hb.Face(sfnt.getvalue()))
 desktop=hb.Font(hb.Face(Path('build/opentype/NovaKingstonSans-'+style+'.otf').read_bytes()))
 a,b=f.getGlyphOrder(),o.getGlyphOrder()
 for text in set(parts):
  assert shaped(small,a,text)==shaped(desktop,b,text),(style,text[:80])
 full.close()
 o.close()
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
assert '#cc5b32' not in Path('build/docs/banner.svg').read_text()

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

for svg in [Path("build/docs/banner.svg").read_text(), *re.findall("<svg .*?</svg>",s,re.S)]:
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
    font=face(Path('build/opentype/NovaKingstonSans-'+style+'.otf'))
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
    hb.shape(face(Path('build/opentype/NovaKingstonSans-'+style+'.otf')),buf)
    assert len(origins)==len(buf.glyph_positions)==len(word)
    advance=0
    for (x,z),pos in zip(origins,buf.glyph_positions):
        assert abs(float(x)-float(origins[0][0])-float(z)*(advance+pos.x_offset))<.002,(style,word,x)
        advance+=pos.x_advance


# Guide measurements use the same approved geometry as the outline checks.
from design_metrics import STYLES as expected_styles
assert sections[:3]==['faces','paragraphs','readability']
assert 'Optical revision' not in s
for kind in ('corner','arches','diagonals'):
    assert s.count(f'class="construction {kind}"')==1,kind
for style,design in expected_styles.items():
    def annotated(kind):
        found=[ET.fromstring(v) for v in re.findall('<svg .*?</svg>',s,re.S)
               if f'class="construction {kind}"' in v and f'aria-label="{style} ·' in v]
        assert len(found)==1,(style,kind)
        return [t.text for t in found[0].findall('{*}text')]
    labels=annotated('levels')
    for name,value in [('Cap',design.cap),('x-height',design.x_height),('Baseline',0)]:
        assert abs(float(labels[labels.index(name)+1])-value)<.01,(style,name,labels)
    measures=annotated('post')
    assert abs(float(measures[1])-design.stem)<.1,(style,measures)
    assert 0<float(measures[3])<design.stem,(style,measures)
    pair=s.split('id="spacing-comparison"',1)[1].split('<h3>'+style+'</h3>',1)[1].split('</div>',1)[0]
    assert pair.index('Kerning off')<pair.index('Kerning on')
    images=re.findall('<svg .*?</svg>',pair,re.S)
    assert len(images)==2
    origins=[ET.fromstring(v).find('{*}path').get('transform') for v in images]
    assert origins[0]==origins[1],style
    assert (images[0]==images[1])==(style=='Monospace'),style

from script_plates import STUDIES, studies
assert set(re.findall(r'<article class="study"[^>]+><h4>(.*?)</h4>',s)) == set(STUDIES)
assert s.count('class="construction script"') == len(STUDIES) == 50
for script in STUDIES:
    assert studies(Path('build/opentype'),script) in s,script
for kind,count in [('corner',1),('assembly',1),('tip',2),('turns',1),('apertures',1),
                   ('extensions',3),('construction-n',2)]:
    assert s.count(f'class="construction {kind}"')==count,kind
assert 'Peak lift  92.88' in s and 'Contact  101.52' in s
for image in re.findall('<svg .*?</svg>',s,re.S):
    if 'class="construction ' not in image:
        assert 'class="guide"' not in image
